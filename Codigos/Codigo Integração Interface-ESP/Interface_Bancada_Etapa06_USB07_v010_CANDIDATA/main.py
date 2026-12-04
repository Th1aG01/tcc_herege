"""Bancada de empuxo — versão 06: kgf como padrão e log de erros.

Execute com: python main.py
Os próximos componentes serão acrescentados em ``self.area_principal``.
"""

import tkinter as tk
import queue
import traceback
from datetime import date
from tkinter import font, ttk, messagebox

from calendario import Calendario
from confirmacao_motor import ConfirmacaoMotor
from componentes import PainelRolavel
from memoria import AbaMemoria
from memoria_usb import AbaMemoriaUSB
from dados_memoria import MemoriaDemonstracao
from perfis_calibracao import BancoPerfis
from calibracao import AbaCalibracao
from log_erros import JanelaLog, RegistroErros, caminho_log_padrao
from comunicacao_usb import ComunicacaoUSB, FalhaUSB, listar_portas, permitir_operacao, permitir_inicio, validar_coeficiente
from aquisicao_usb import AmostrasAoVivo, validar_metadados, validar_encerramento


VERSAO = "06 / USB 07 v0.1.0 candidata"


def formatar_tempo(segundos):
    """Minutos, segundos e décimos, sem arredondar para um instante futuro."""
    decimos = max(0, int(segundos * 10))
    minutos, restante = divmod(decimos, 600)
    segundos, decimal = divmod(restante, 10)
    return f"{minutos:02d}:{segundos:02d}.{decimal}"


# Todas as cores ficam aqui para facilitar os ajustes durante o projeto.
TEMAS = {
    "escuro": {
        "fundo": "#101419",
        "superficie": "#171D25",
        "texto": "#F1F5F9",
        "secundario": "#A8B4C5",
        "borda": "#303B4A",
        "botao": "#1C2430",
        "hover": "#2A3748",
        "destaque": "#315FBB",
        "destaque_hover": "#3D6ECD",
        "foco": "#AAC8FF",
        "campo": "#10161E",
        "motor": "#FF939C",
        "motor_fundo": "#2D1B23",
        "motor_hover": "#45222D",
        "motor_borda": "#D85B6B",
        "confirmar_motor": "#B42338",
        "confirmar_motor_hover": "#CE3047",
        "conectado": "#7CD7AB",
        "curva": "#7CB6FF",
        "desativado": "#768496",
    },
    "claro": {
        "fundo": "#EEF2F6",
        "superficie": "#FFFFFF",
        "texto": "#182536",
        "secundario": "#526277",
        "borda": "#CED7E3",
        "botao": "#F8FAFC",
        "hover": "#E2E9F2",
        "destaque": "#2854AA",
        "destaque_hover": "#1D438E",
        "foco": "#173873",
        "campo": "#F8FAFC",
        "motor": "#A61F33",
        "motor_fundo": "#FFF3F4",
        "motor_hover": "#FFE2E6",
        "motor_borda": "#C64356",
        "confirmar_motor": "#B42338",
        "confirmar_motor_hover": "#911B2D",
        "conectado": "#176A45",
        "curva": "#2854AA",
        "desativado": "#778393",
    },
}


class BancadaApp(tk.Tk):
    """Janela única que receberá as funções da bancada, passo a passo."""

    def __init__(self, caminho_perfis=None, caminho_log=None):
        super().__init__()
        self.withdraw()  # Exibe a janela depois de aplicar as cores iniciais.
        self.title(f"Bancada de empuxo | Etapa {VERSAO}")
        self.minsize(640, 420)
        self.resizable(True, True)

        self.tema = tk.StringVar(self, value="escuro")
        self.nome_teste = tk.StringVar(self)
        self.data_teste = date.today()
        self.data_texto = tk.StringVar(self, value=f"{self.data_teste:%d/%m/%Y}")
        self.status_teste = tk.StringVar(self, value="Pronto para iniciar")
        self.em_teste = False
        self.perfil_carregado = None
        self.perfil_texto = tk.StringVar(self, value="Perfil na interface: nenhum")
        self.tempo_texto = tk.StringVar(self, value="00:00.0")
        self.feedback = tk.StringVar(self, value="Pronto.")
        self._cronometro_after = None
        self._grafico_after = None
        self.amostras_usb = AmostrasAoVivo()
        self.usb_aquisicao_estado = "parado"
        self.usb_ensaio_id = None
        self.usb_ensaio_resumo = None
        self._confirmacao_motor = None
        self._resumo_compacto = None
        self._calendario = None
        self._layout_compacto = None
        self._cabecalho_baixo = None
        self._margem_atual = None
        self._ajuste_pendente = None
        self._janela_log = None
        self._log_after = None
        self._usb_after = None
        self.usb_porta = tk.StringVar(self)
        self.usb_informacoes = tk.StringVar(self, value="USB ainda não conectado.")
        self.comunicacao_usb = ComunicacaoUSB()
        self.usb_status_real = None
        self.usb_pronto = False
        self.usb_operacao_pendente = None
        self.usb_perfil_aplicado = None
        self.usb_perfil_em_envio = None
        self.usb_calibracao_texto = tk.StringVar(
            self, value="Calibração ESP32: aguardando conexão. Valores locais não foram enviados.")
        self.inicio_bloqueio_texto = tk.StringVar(
            self, value="Início bloqueado: aguardando STATUS do ESP32.")
        self._conexoes = {"USB": "desconectado", "LoRa": "desconectado"}

        familias = set(font.families(self))
        self.fonte = next(
            (nome for nome in ("Aptos", "Segoe UI", "DejaVu Sans") if nome in familias),
            font.nametofont("TkDefaultFont").actual("family"),
        )

        self.estilo = ttk.Style(self)
        self.estilo.theme_use("clam")
        # Mantém o comportamento de seleção dos radiobuttons com visual de botão.
        self.estilo.layout("Tema.TRadiobutton", self.estilo.layout("TButton"))

        self.banco_perfis = BancoPerfis(caminho_perfis)
        self.registro_erros = RegistroErros(caminho_log or caminho_log_padrao(self.banco_perfis.caminho.parent))
        if self.banco_perfis.erro_leitura:
            self.registrar_erro("Leitura dos perfis", self.banco_perfis.erro_leitura)
        for aviso in self.banco_perfis.avisos:
            self.registrar_erro("Compatibilidade dos perfis", aviso, nivel="AVISO")
        try:
            self.banco_memoria = MemoriaDemonstracao.carregar_exemplos()
        except (OSError, ValueError, KeyError, TypeError) as erro:
            self.banco_memoria = MemoriaDemonstracao([])
            self.registrar_erro("Memória de demonstração", str(erro), traceback.format_exc())
        self._criar_tela()
        self._atualizar_controles_ensaio()
        self.aplicar_tema()
        self._posicionar_janela()
        self.bind("<Configure>", self._ao_redimensionar)
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.deiconify()
        self._agendar_layout()
        self._atualizar_log()
        self._listar_portas_usb()
        self._processar_eventos_usb()

    def registrar_erro(self, origem, mensagem, detalhes="", nivel="ERRO"):
        """Ponto de entrada para a interface e para a futura integração com o ESP."""
        return self.registro_erros.registrar(origem, mensagem, detalhes, nivel)

    def report_callback_exception(self, tipo, erro, pilha):
        detalhes = "".join(traceback.format_exception(tipo, erro, pilha))
        if hasattr(self, "registro_erros"):
            self.registrar_erro("Interface", f"{tipo.__name__}: {erro}", detalhes)
            self.feedback.set("Ocorreu um erro. Consulte o Log de erros.")
        else:
            traceback.print_exception(tipo, erro, pilha)

    def abrir_log(self, evento=None):
        if self._janela_log is not None and self._janela_log.winfo_exists():
            self._janela_log.lift()
            self._janela_log.atualizar()
        else:
            self._janela_log = JanelaLog(self)

    def _atualizar_log(self):
        self._log_after = None
        quantidade = len(self.registro_erros.listar())
        self.botao_log.configure(text=f"Log de erros ({quantidade})" if quantidade else "Log de erros")
        if self._janela_log is not None and self._janela_log.winfo_exists():
            self._janela_log.atualizar()
        self._log_after = self.after(250, self._atualizar_log)

    def _criar_tela(self):
        """Cabeçalho, painel esquerdo e espaço livre à direita."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.conteudo = ttk.Frame(self, style="Fundo.TFrame", padding=28)
        self.conteudo.grid(row=0, column=0, sticky="nsew")
        self.conteudo.columnconfigure(0, weight=1)
        self.conteudo.rowconfigure(1, weight=1)

        self.cabecalho = ttk.Frame(self.conteudo, style="Fundo.TFrame")
        self.cabecalho.grid(row=0, column=0, sticky="ew")
        self.cabecalho.columnconfigure(0, weight=1)

        self.bloco_titulo = ttk.Frame(self.cabecalho, style="Fundo.TFrame")
        self.bloco_titulo.grid(row=0, column=0, sticky="w")
        self.titulo = ttk.Label(
            self.bloco_titulo,
            text="Bancada de empuxo",
            style="Titulo.TLabel",
        )
        self.titulo.grid(row=0, column=0, sticky="w")
        self.subtitulo = ttk.Label(
            self.bloco_titulo,
            text="Ensaios e memória ESP32 via USB · Calibração não metrologicamente comprovada",
            style="Secundario.TLabel",
        )
        self.subtitulo.grid(row=1, column=0, sticky="w", pady=(5, 0))

        self.seletor_tema = ttk.Frame(self.cabecalho, style="Fundo.TFrame")
        self.seletor_tema.grid(row=0, column=1, sticky="e", padx=(28, 0))
        ttk.Label(
            self.seletor_tema, text="Tema", style="Secundario.TLabel"
        ).grid(row=0, column=0, padx=(0, 12))

        self.botoes_tema = {}
        for coluna, (valor, texto) in enumerate(
            (("escuro", "Escuro"), ("claro", "Claro")), start=1
        ):
            botao = ttk.Radiobutton(
                self.seletor_tema,
                text=texto,
                value=valor,
                variable=self.tema,
                command=self.aplicar_tema,
                style="Tema.TRadiobutton",
                width=7,
                takefocus=True,
                cursor="hand2",
            )
            botao.grid(row=0, column=coluna, padx=(0, 6 if coluna == 1 else 0))
            self.botoes_tema[valor] = botao

        self.abas = ttk.Notebook(self.conteudo, style="Bancada.TNotebook")
        self.abas.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        self.corpo = ttk.Frame(self.abas, style="Fundo.TFrame", padding=(0, 12, 0, 0))
        self.abas.add(self.corpo, text="Ensaio")
        self.corpo.columnconfigure(1, weight=1)
        self.corpo.rowconfigure(0, weight=1)
        self.painel_esquerdo = PainelRolavel(self.corpo)
        self.painel_esquerdo.grid(row=0, column=0, sticky="nsew")
        self._criar_painel_esquerdo()

        # Resumo sempre visível, independente da rolagem dos comandos à esquerda.
        self.area_principal = tk.Frame(
            self.corpo, borderwidth=0, highlightthickness=1
        )
        self.area_principal.grid(row=0, column=1, sticky="nsew", padx=(20, 0))
        self.area_principal.columnconfigure(0, weight=1)
        self.area_principal.rowconfigure(2, weight=1)
        self._criar_resumo()
        self.area_principal.bind("<Configure>", lambda evento: self._agendar_layout())
        self.memoria_container = ttk.Frame(self.abas, style="Fundo.TFrame", padding=(0, 12, 0, 0))
        self.memoria_container.columnconfigure(0, weight=1)
        self.memoria_container.rowconfigure(0, weight=1)
        self.subabas_memoria = ttk.Notebook(self.memoria_container, style="Bancada.TNotebook")
        self.subabas_memoria.grid(row=0, column=0, sticky="nsew")
        self.aba_memoria_real = AbaMemoriaUSB(self.subabas_memoria, self)
        self.subabas_memoria.add(self.aba_memoria_real, text="ESP32 · LittleFS real")
        self.aba_memoria = AbaMemoria(self.subabas_memoria, self, self.banco_memoria)
        self.subabas_memoria.add(self.aba_memoria, text="Exemplos (demonstração)")
        self.abas.add(self.memoria_container, text="Memória de testes")
        self.aba_calibracao = AbaCalibracao(self.abas, self, self.banco_perfis)
        self.abas.add(self.aba_calibracao, text="Calibração")

    def _criar_resumo(self):
        self.resumo = ttk.Frame(self.area_principal, style="Painel.TFrame", padding=16)
        self.resumo.grid(row=0, column=0, sticky="ew")
        self.resumo.columnconfigure(0, weight=1)
        self.bloco_cronometro = ttk.Frame(self.resumo, style="Painel.TFrame")
        self.bloco_cronometro.grid(row=0, column=0, sticky="nw")
        ttk.Label(
            self.bloco_cronometro, text="Tempo do teste", style="Discreto.TLabel"
        ).grid(sticky="w")
        ttk.Label(
            self.bloco_cronometro, textvariable=self.tempo_texto, style="Cronometro.TLabel"
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        self.bloco_conexoes = ttk.Frame(self.resumo, style="Painel.TFrame")
        self.bloco_conexoes.grid(row=0, column=1, sticky="ne", padx=(24, 0))
        ttk.Label(
            self.bloco_conexoes, text="Conexões", style="Discreto.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.indicadores_conexao = {}
        for linha, canal in enumerate(("USB", "LoRa"), 1):
            indicador = ttk.Label(
                self.bloco_conexoes, text=f"● {canal}: desconectado",
                style="Desconectado.TLabel",
            )
            indicador.grid(row=linha, column=0, sticky="w", pady=2)
            self.indicadores_conexao[canal] = indicador

        ttk.Separator(self.area_principal, style="Painel.TSeparator").grid(
            row=1, column=0, sticky="ew", padx=16
        )
        # Canvas reaproveitado para a curva real; sem gerar pontos artificiais.
        self.canvas_grafico = tk.Canvas(
            self.area_principal, width=1, height=1, bd=0, highlightthickness=0
        )
        self.canvas_grafico.grid(row=2, column=0, sticky="nsew", padx=16, pady=12)
        self._aviso_grafico = self.canvas_grafico.create_text(
            0, 0, text="Leitura calculada × tempo do ESP32\nSem amostras USB (não calibradas)",
            font=(self.fonte, 10), justify="center", tags=("estado_vazio",),
        )
        self.canvas_grafico.bind("<Configure>", self._posicionar_aviso_grafico)
        self.rotulo_feedback = ttk.Label(
            self.area_principal, textvariable=self.feedback, style="Discreto.TLabel",
            wraplength=300, justify="left",
        )
        self.rotulo_feedback.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))

    def _posicionar_aviso_grafico(self, evento=None):
        largura = self.canvas_grafico.winfo_width()
        altura = self.canvas_grafico.winfo_height()
        self.canvas_grafico.coords(self._aviso_grafico, largura / 2, altura / 2)
        self.canvas_grafico.itemconfigure(self._aviso_grafico, width=max(40, largura - 16))

    def atualizar_indicador_conexao(self, canal, estado):
        """Somente apresentação; futuramente chamada pela integração, na thread da UI."""
        estilos = {
            "desconectado": "Desconectado.TLabel",
            "conectado": "Conectado.TLabel",
            "erro": "ErroConexao.TLabel",
        }
        if canal not in self.indicadores_conexao or estado not in estilos:
            raise ValueError("Canal ou estado de conexão desconhecido")
        if estado == "erro" and self._conexoes.get(canal) != "erro":
            self.registrar_erro(canal, f"A integração informou uma falha na conexão {canal}.")
        self._conexoes[canal] = estado
        self.indicadores_conexao[canal].configure(text=f"● {canal}: {estado}", style=estilos[estado])

    def _criar_painel_esquerdo(self):
        painel = self.painel_esquerdo.conteudo
        ttk.Label(painel, text="Dados do teste", style="Secao.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(painel, textvariable=self.status_teste, style="Discreto.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 16)
        )

        ttk.Label(painel, text="Nome do teste", style="Campo.TLabel").grid(
            row=2, column=0, sticky="w", pady=(0, 6)
        )
        self.entrada_nome = ttk.Entry(
            painel, textvariable=self.nome_teste, style="Campo.TEntry", width=1
        )
        self.entrada_nome.grid(row=3, column=0, sticky="ew")

        ttk.Label(painel, text="Data do teste", style="Campo.TLabel").grid(
            row=4, column=0, sticky="w", pady=(12, 6)
        )
        linha_data = ttk.Frame(painel, style="Painel.TFrame")
        linha_data.grid(row=5, column=0, sticky="ew")
        linha_data.columnconfigure(0, weight=1)
        self.campo_data = ttk.Entry(
            linha_data, textvariable=self.data_texto, width=11,
            state="readonly", style="Campo.TEntry", takefocus=False,
        )
        self.campo_data.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.campo_data.bind("<Button-1>", lambda evento: self.abrir_calendario())
        self.botao_data = ttk.Button(
            linha_data, text="Calendário", style="Acao.TButton",
            command=self.abrir_calendario, compound="left",
        )
        self.botao_data.grid(row=0, column=1, sticky="ew")

        ttk.Label(painel, text="Observações", style="Campo.TLabel").grid(
            row=6, column=0, sticky="w", pady=(12, 6)
        )
        linha_obs = ttk.Frame(painel, style="Painel.TFrame")
        linha_obs.grid(row=7, column=0, sticky="ew")
        linha_obs.columnconfigure(0, weight=1)
        self.observacoes = tk.Text(
            linha_obs, height=3, width=1, wrap="word", undo=True,
            font=(self.fonte, 10), padx=8, pady=8, bd=0, highlightthickness=1,
        )
        self.observacoes.grid(row=0, column=0, sticky="ew")
        barra_obs = ttk.Scrollbar(
            linha_obs, orient="vertical", command=self.observacoes.yview,
            style="Painel.Vertical.TScrollbar",
        )
        barra_obs.grid(row=0, column=1, sticky="ns")
        self.observacoes.configure(yscrollcommand=barra_obs.set)
        self.observacoes.bind("<Tab>", lambda evento: self._mudar_foco(self.observacoes, 1))
        self.observacoes.bind("<Shift-Tab>", lambda evento: self._mudar_foco(self.observacoes, -1))
        self.observacoes.bind("<ISO_Left_Tab>", lambda evento: self._mudar_foco(self.observacoes, -1))

        ttk.Separator(painel, style="Painel.TSeparator").grid(
            row=8, column=0, sticky="ew", pady=16
        )
        self.botao_calibrar = ttk.Button(
            painel, text="Calibração", style="Acao.TButton",
            command=lambda: self.abrir_calibracao(editor=True),
        )
        self.botao_calibrar.grid(row=9, column=0, sticky="ew", pady=(0, 8))
        self.botao_perfis = ttk.Button(
            painel, text="Perfis de calibração", style="Acao.TButton",
            command=self.abrir_calibracao,
        )
        self.botao_perfis.grid(row=10, column=0, sticky="ew", pady=(0, 6))
        self.rotulo_perfil = ttk.Label(
            painel, textvariable=self.perfil_texto, style="Discreto.TLabel",
            wraplength=265, justify="left",
        )
        self.rotulo_perfil.grid(row=11, column=0, sticky="ew", pady=(0, 12))
        self.botao_tara = ttk.Button(
            painel, text="Tara / zerar leitura", style="Acao.TButton",
            command=self._executar_tara_usb, state="disabled",
        )
        self.botao_tara.grid(row=12, column=0, sticky="ew", pady=(0, 8))
        linha_execucao = ttk.Frame(painel, style="Painel.TFrame")
        linha_execucao.grid(row=13, column=0, sticky="ew")
        linha_execucao.columnconfigure((0, 1), weight=1, uniform="execucao")
        self.botao_iniciar = ttk.Button(
            linha_execucao, text="Iniciar teste", style="Primario.TButton",
            command=self._iniciar_teste, state="disabled",
        )
        self.botao_iniciar.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.botao_parar = ttk.Button(
            linha_execucao, text="Parar teste", style="Acao.TButton",
            command=self._parar_teste, state="disabled",
        )
        self.botao_parar.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self.rotulo_condicao_inicio = ttk.Label(
            linha_execucao, textvariable=self.inicio_bloqueio_texto,
            style="Discreto.TLabel", wraplength=315, justify="left")
        self.rotulo_condicao_inicio.grid(row=1, column=0, columnspan=2,
                                        sticky="ew", pady=(5, 0))
        self.moldura_motor = tk.Frame(painel, bd=0, padx=2, pady=2)
        self.moldura_motor.grid(row=14, column=0, sticky="ew", pady=(12, 0))
        self.botao_motor = ttk.Button(
            self.moldura_motor, text="Iniciar motor (indisponível)", style="Motor.TButton",
            command=self._solicitar_inicio_motor, state="disabled",
        )
        self.botao_motor.pack(fill="x")

        ttk.Separator(painel, style="Painel.TSeparator").grid(
            row=15, column=0, sticky="ew", pady=16
        )
        self.botao_limpar = ttk.Button(
            painel, text="Limpar gráfico", style="Acao.TButton", command=self._limpar_grafico
        )
        self.botao_limpar.grid(row=16, column=0, sticky="ew", pady=(0, 8))
        self.botao_salvar = ttk.Button(
            painel, text="Salvar teste (demonstração)", style="Acao.TButton",
            command=lambda: self._mostrar_previa("Salvar teste"),
        )
        self.botao_salvar.grid(row=17, column=0, sticky="ew", pady=(0, 8))
        self.botao_lora = ttk.Button(
            painel, text="Transmitir por LoRa (demonstração)", style="Acao.TButton",
            command=lambda: self._mostrar_previa("Transmitir por LoRa"),
        )
        self.botao_lora.grid(row=18, column=0, sticky="ew")
        ttk.Separator(painel, style="Painel.TSeparator").grid(
            row=19, column=0, sticky="ew", pady=16
        )
        self.botao_memoria = ttk.Button(
            painel, text="Memória de testes", style="Acao.TButton",
            command=self.abrir_memoria,
        )
        self.botao_memoria.grid(row=20, column=0, sticky="ew")
        self.botao_log = ttk.Button(painel, text="Log de erros", style="Acao.TButton", command=self.abrir_log)
        self.botao_log.grid(row=21, column=0, sticky="ew", pady=(8, 0))

        # USB 01: a camada serial fica isolada em comunicacao_usb.py.
        ttk.Separator(painel, style="Painel.TSeparator").grid(
            row=22, column=0, sticky="ew", pady=16
        )
        ttk.Label(painel, text="Conexão USB · Etapas 01–03", style="Secao.TLabel").grid(
            row=23, column=0, sticky="w", pady=(0, 8)
        )
        linha_porta = ttk.Frame(painel, style="Painel.TFrame")
        linha_porta.grid(row=24, column=0, sticky="ew")
        linha_porta.columnconfigure(0, weight=1)
        self.seletor_usb = ttk.Combobox(
            linha_porta, textvariable=self.usb_porta, state="readonly",
            style="Porta.TCombobox", width=15,
        )
        self.seletor_usb.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.botao_portas_usb = ttk.Button(
            linha_porta, text="Atualizar COMs", style="Acao.TButton",
            command=self._listar_portas_usb,
        )
        self.botao_portas_usb.grid(row=0, column=1)
        linha_conexao = ttk.Frame(painel, style="Painel.TFrame")
        linha_conexao.grid(row=25, column=0, sticky="ew", pady=(8, 0))
        linha_conexao.columnconfigure((0, 1), weight=1, uniform="usb")
        self.botao_conectar_usb = ttk.Button(
            linha_conexao, text="Conectar", style="Primario.TButton",
            command=self._conectar_usb,
        )
        self.botao_conectar_usb.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.botao_desconectar_usb = ttk.Button(
            linha_conexao, text="Desconectar", style="Acao.TButton",
            command=self._desconectar_usb, state="disabled",
        )
        self.botao_desconectar_usb.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self.botao_status_usb = ttk.Button(
            painel, text="Consultar STATUS", style="Acao.TButton",
            command=self._consultar_status_usb, state="disabled",
        )
        self.botao_status_usb.grid(row=26, column=0, sticky="ew", pady=(8, 0))
        self.rotulo_usb = ttk.Label(
            painel, textvariable=self.usb_informacoes, style="Discreto.TLabel",
            wraplength=265, justify="left",
        )
        self.rotulo_usb.grid(row=27, column=0, sticky="ew", pady=(8, 0))
        ttk.Separator(painel, style="Painel.TSeparator").grid(
            row=28, column=0, sticky="ew", pady=(12, 10))
        ttk.Label(painel, text="Calibração e tara · USB 02", style="Secao.TLabel").grid(
            row=29, column=0, sticky="w", pady=(0, 8))
        self.botao_aplicar_coeficiente = ttk.Button(
            painel, text="Aplicar coeficiente do perfil ao ESP32", style="Acao.TButton",
            command=self._aplicar_calibracao_usb, state="disabled")
        self.botao_aplicar_coeficiente.grid(row=30, column=0, sticky="ew", pady=(0, 8))
        self.botao_consultar_calibracao = ttk.Button(
            painel, text="Consultar calibração no ESP32", style="Acao.TButton",
            command=self._consultar_calibracao_usb, state="disabled")
        self.botao_consultar_calibracao.grid(row=31, column=0, sticky="ew", pady=(0, 8))
        self.rotulo_calibracao_usb = ttk.Label(
            painel, textvariable=self.usb_calibracao_texto, style="Discreto.TLabel",
            wraplength=265, justify="left")
        self.rotulo_calibracao_usb.grid(row=32, column=0, sticky="ew", pady=(0, 8))
        self.bind("<Control-l>", self.abrir_log)
        self.painel_esquerdo.vincular_controles()

    def _listar_portas_usb(self):
        try:
            portas = listar_portas()
        except FalhaUSB as erro:
            self.usb_informacoes.set(str(erro))
            self.registrar_erro("USB", str(erro), nivel="AVISO")
            return
        nomes = [nome for nome, _ in portas]
        atual = self.usb_porta.get()
        self.seletor_usb.configure(values=nomes)
        if atual not in nomes:
            self.usb_porta.set(nomes[0] if nomes else "")
        if not nomes:
            self.usb_informacoes.set("Nenhuma porta serial detectada. Verifique cabo e driver.")

    def _conectar_usb(self):
        porta = self.usb_porta.get()
        if not porta:
            self.feedback.set("Selecione uma porta COM antes de conectar.")
            return
        self.botao_conectar_usb.state(["disabled"])
        self.botao_desconectar_usb.state(["!disabled"])
        self.botao_portas_usb.state(["disabled"])
        self.seletor_usb.state(["disabled"])
        self.usb_informacoes.set(f"Conectando em {porta} / 115200 baud...")
        self.usb_pronto = False
        self.usb_status_real = None
        self._atualizar_controles_calibracao_usb()
        self._atualizar_controles_ensaio()
        self.comunicacao_usb.conectar(porta)

    def _desconectar_usb(self):
        self.comunicacao_usb.desconectar()
        self.usb_informacoes.set("Desconectando USB...")
        self.botao_status_usb.state(["disabled"])

    def _consultar_status_usb(self):
        self.botao_status_usb.state(["disabled"])
        self.comunicacao_usb.consultar_status()

    def _atualizar_controles_calibracao_usb(self):
        livre = (self.usb_pronto and self.usb_operacao_pendente is None
                 and self.usb_aquisicao_estado == "parado" and not self.em_teste)
        disponivel = livre and isinstance(self.usb_status_real, dict)
        status = self.usb_status_real if disponivel else None
        motivo = permitir_operacao(status, "CONFIGURAR_CALIBRACAO") if status else "Não conectado"
        pode_configurar = disponivel and self.perfil_carregado is not None and motivo is None
        pode_tara = disponivel and permitir_operacao(status, "TARA") is None
        self.botao_aplicar_coeficiente.state(["!disabled"] if pode_configurar else ["disabled"])
        self.botao_consultar_calibracao.state(["!disabled"] if livre else ["disabled"])
        self.botao_tara.state(["!disabled"] if pode_tara else ["disabled"])
        # Inclui o bloqueio visual do início assim que começa calibração/tara.
        self._atualizar_controles_ensaio()

    def _atualizar_calibracao_usb(self, status):
        calibracao, tara = status.get("calibracao", {}), status.get("tara", {})
        if not isinstance(calibracao, dict) or not isinstance(tara, dict):
            self.usb_calibracao_texto.set("STATUS do ESP32 sem campos de calibração/tara.")
            return
        coef = calibracao.get("coeficiente", "?")
        configurada = calibracao.get("configurada") is True
        pronta = calibracao.get("pronta_para_uso") is True
        if tara.get("em_andamento") is True:
            texto_tara = f"executando ({tara.get('leituras', '?')}/{tara.get('necessarias', 10)} leituras)"
        else:
            texto_tara = "pronta" if tara.get("pronta") is True else "pendente"
        self.usb_calibracao_texto.set(
            f"ESP32: coeficiente {coef} contagens/kgf\n"
            f"Configuração: {'recebida' if configurada else 'não configurada'} | Tara: {texto_tara}\n"
            f"Pronta operacionalmente: {'sim' if pronta else 'não'}.\n"
            "A configuração não comprova calibração física. Não usar valor provisório para medições.")

    def _aplicar_calibracao_usb(self):
        perfil = self.perfil_carregado
        if perfil is None or self.banco_perfis.erro_leitura:
            self.feedback.set("Carregue um perfil válido antes de configurar o ESP32.")
            return
        if not self.usb_pronto or self.usb_operacao_pendente or self.em_teste:
            self.feedback.set("USB não está pronto para alterar a calibração.")
            return
        motivo = permitir_operacao(self.usb_status_real, "CONFIGURAR_CALIBRACAO")
        if motivo:
            self.feedback.set(motivo)
            return
        try:
            coeficiente = validar_coeficiente(perfil.coeficiente)
        except ValueError as erro:
            self.registrar_erro("Calibração USB", str(erro))
            self.feedback.set(str(erro))
            return
        confirmar = messagebox.askyesno(
            "Aplicar calibração ao ESP32",
            f"Perfil: {perfil.nome}\nCoeficiente: {coeficiente:g} contagens/kgf.\n\n"
            "A operação invalida a tara atual. Execute uma nova TARA sem carga.\n"
            "Confirma o envio? Esta ação NÃO valida metrologicamente o coeficiente.",
            parent=self)
        if not confirmar:
            return
        self.usb_operacao_pendente = "CONFIGURAR_CALIBRACAO"
        self.usb_perfil_em_envio = perfil
        self.usb_perfil_aplicado = None
        self.usb_calibracao_texto.set("Enviando coeficiente; aguardando confirmação e STATUS do ESP32...")
        self._atualizar_controles_calibracao_usb()
        self.comunicacao_usb.configurar_calibracao(coeficiente)

    def _consultar_calibracao_usb(self):
        if not self.usb_pronto or self.usb_operacao_pendente:
            return
        self.usb_operacao_pendente = "CONSULTAR_CALIBRACAO"
        self._atualizar_controles_calibracao_usb()
        self.feedback.set("Consultando calibração e tara do ESP32...")
        self.comunicacao_usb.consultar_calibracao()

    def _executar_tara_usb(self):
        if not self.usb_pronto or self.usb_operacao_pendente or self.em_teste:
            self.feedback.set("USB indisponível ou operação pendente. Tara não enviada.")
            return
        motivo = permitir_operacao(self.usb_status_real, "TARA")
        if motivo:
            self.feedback.set(motivo)
            return
        if not messagebox.askyesno("Executar tara", "Confirma que a célula está SEM CARGA?\n\n"
                                   "A tara depende de 10 leituras do HX711. A aceitação do comando não indica conclusão.",
                                   parent=self):
            return
        self.usb_operacao_pendente = "TARA"
        self.usb_calibracao_texto.set("Tara solicitada; aguardando confirmação terminal do ESP32...")
        self._atualizar_controles_calibracao_usb()
        self.comunicacao_usb.executar_tara()

    def _atualizar_controles_memoria_usb(self):
        """Habilita leitura REAL apenas com estado confirmado e nenhuma operação em curso."""
        if not hasattr(self, "aba_memoria_real"):
            return
        status = self.usb_status_real if isinstance(self.usb_status_real, dict) else {}
        livre = (self.usb_pronto and self.usb_operacao_pendente is None
                 and self.usb_aquisicao_estado == "parado" and not self.em_teste
                 and status.get("estado") == "OCIOSO"
                 and status.get("armazenamento", {}).get("pronto") is True
                 and not status.get("aquisicao", {}).get("ativa")
                 and not status.get("aquisicao", {}).get("preparando")
                 and not status.get("catalogo", {}).get("ocupado"))
        self.aba_memoria_real.atualizar_estado(self.usb_pronto, livre)

    def _atualizar_controles_ensaio(self):
        motivo = permitir_inicio(self.usb_status_real)
        pode_iniciar = (self.usb_pronto and self.usb_operacao_pendente is None
                        and self.usb_aquisicao_estado == "parado" and motivo is None)
        pode_finalizar = (self.usb_pronto and self.usb_operacao_pendente is None
                          and self.usb_aquisicao_estado == "ativo")
        self.botao_iniciar.state(["!disabled"] if pode_iniciar else ["disabled"])
        self.botao_parar.state(["!disabled"] if pode_finalizar else ["disabled"])
        if pode_iniciar:
            texto = "Início liberado operacionalmente (calibração física não verificada)."
        elif not self.usb_pronto:
            texto = "Início bloqueado: conecte o ESP32 e aguarde STATUS."
        elif self.usb_operacao_pendente is not None:
            texto = "Início bloqueado: aguarde calibração/tara ou consulta em andamento."
        elif self.usb_aquisicao_estado != "parado":
            texto = "Início bloqueado: ensaio em andamento ou estado incerto."
        else:
            texto = f"Início bloqueado: {motivo}."
        self.inicio_bloqueio_texto.set(texto)
        self._atualizar_controles_memoria_usb()

    def _estado_ensaio_incerto(self, motivo):
        if self.usb_aquisicao_estado in ("solicitado", "preparando", "ativo", "finalizando", "incerto"):
            self.usb_aquisicao_estado = "incerto"
            self.em_teste = True  # bloqueia mudanças locais até nova confirmação do ESP32
            self.status_teste.set("Estado desconhecido; consultar ESP32")
            self.feedback.set(f"{motivo}. USB desconectado NÃO interrompe aquisição/LittleFS.")
            self._atualizar_controles_ensaio()
            self._atualizar_controles_calibracao_usb()

    def _inicio_confirmado_usb(self, ensaio):
        ensaio_id = ensaio.get("id")
        if not isinstance(ensaio_id, str) or not ensaio_id:
            return
        if self.amostras_usb.ensaio_id != ensaio_id:
            self.canvas_grafico.delete("dados")
            self.canvas_grafico.itemconfigure(self._aviso_grafico, state="normal")
            self.tempo_texto.set("00:00.0")
        self.amostras_usb.selecionar(ensaio_id)
        self.usb_ensaio_id = ensaio_id
        self.usb_aquisicao_estado = "ativo"
        self.em_teste = True
        self.status_teste.set(f"Adquirindo: {ensaio_id}")
        self.feedback.set(f"AQUISIÇÃO CONFIRMADA pelo ESP32. {len(self.amostras_usb.registros)} amostras USB recebidas.")
        self.aba_calibracao.atualizar_acoes()
        self._atualizar_controles_ensaio()
        self._atualizar_controles_calibracao_usb()

    def _encerramento_confirmado_usb(self, evento):
        resumo = evento["ensaio"]
        ident = resumo.get("id")
        if ident != self.usb_ensaio_id:
            self.registrar_erro("Aquisição USB", "Encerramento de ensaio inesperado; verifique STATUS", nivel="AVISO")
            return
        self.usb_ensaio_resumo = resumo
        self.em_teste = False
        self.usb_aquisicao_estado = "parado"
        duracao = resumo.get("duracao_ms")
        if type(duracao) is int and duracao >= 0:
            self.tempo_texto.set(formatar_tempo(duracao / 1000))
        gravadas = resumo.get("amostras")
        recebidas = len(self.amostras_usb.registros)
        aviso = f"Gravadas no ESP: {gravadas}; recebidas via USB: {recebidas}."
        if evento["sucesso"]:
            self.status_teste.set("Concluído (fechamento confirmado)")
            self.feedback.set(f"Ensaio {ident} concluído. {aviso} Gravação preservada no ESP32.")
        else:
            self.status_teste.set("Falha/registro sem confirmação de fechamento")
            self.feedback.set(f"Ensaio {ident}: {evento['detalhe']}. {aviso}")
            self.registrar_erro("Aquisição USB", f"Ensaio {ident} sem confirmação de fechamento: {evento['detalhe']}")
        self.aba_calibracao.atualizar_acoes()
        self._atualizar_controles_ensaio()
        self._atualizar_controles_calibracao_usb()

    def _processar_eventos_usb(self):
        """Único lugar que conecta notificações do worker aos widgets Tk."""
        self._usb_after = None
        for _ in range(80):
            try:
                evento = self.comunicacao_usb.eventos.get_nowait()
            except queue.Empty:
                break
            tipo = evento["tipo"]
            if tipo.startswith("lora_"):
                self.aba_memoria_real.evento_lora(evento)
            if tipo.startswith("catalogo_") or tipo.startswith("recuperacao_"):
                self.aba_memoria_real.receber_evento(evento)
            if tipo == "conectando":
                self.aba_memoria_real.invalidar_sessao()
                self._estado_ensaio_incerto("Nova identificação USB")
                self.usb_pronto = False
                self.usb_status_real = None
                self.usb_operacao_pendente = None
                self.usb_perfil_aplicado = None
                self.usb_perfil_em_envio = None
                self._atualizar_controles_ensaio()
                self.usb_calibracao_texto.set("Aguardando STATUS após identificação USB...")
                self._atualizar_controles_calibracao_usb()
                self.atualizar_indicador_conexao("USB", "desconectado")
                self.botao_status_usb.state(["disabled"])
                self.usb_informacoes.set(f"Identificando ESP32 em {evento['porta']}...")
            elif tipo == "identificado":
                identidade = evento["identidade"]
                self.usb_informacoes.set(
                    f"ESP32 identificado: {identidade['dispositivo']}\n"
                    f"Sessão: {identidade['sessao']}\n"
                    f"Firmware: {identidade.get('firmware', '?')} — consultando STATUS..."
                )
            elif tipo == "consultando":
                self.botao_status_usb.state(["disabled"])
            elif tipo == "status":
                status, ident = evento["status"], evento["identidade"]
                self.usb_pronto = True
                self.usb_status_real = status
                if self.usb_perfil_aplicado is not None:
                    coef_atual = status.get("calibracao", {}).get("coeficiente")
                    if (status.get("calibracao", {}).get("configurada") is not True
                            or coef_atual != self.usb_perfil_aplicado.coeficiente):
                        self.usb_perfil_aplicado = None
                self._atualizar_calibracao_usb(status)
                # Somente STATUS/eventos confiáveis podem reconciliar a aquisição.
                aquisicao = status.get("aquisicao", {})
                if self.usb_aquisicao_estado in ("incerto", "finalizando") and isinstance(aquisicao, dict):
                    resumo = status.get("ensaio", {})
                    identificado = (isinstance(resumo, dict) and self.usb_ensaio_id is not None
                                    and resumo.get("id") == self.usb_ensaio_id)
                    if identificado and aquisicao.get("ativa") is True and resumo.get("iniciado") is True:
                        self._inicio_confirmado_usb(resumo)
                    elif identificado and aquisicao.get("preparando") is True:
                        self.usb_aquisicao_estado = "preparando"
                        self.em_teste = False
                        self.status_teste.set("PREPARANDO no ESP32; aguarde confirmação")
                    elif not aquisicao.get("ativa") and not aquisicao.get("preparando"):
                        resumo = status.get("ensaio", {})
                        if (isinstance(resumo, dict) and self.usb_ensaio_id is not None
                                and resumo.get("id") == self.usb_ensaio_id
                                and resumo.get("resultado") in ("CONCLUIDO", "FALHOU")):
                            sucesso, detalhe = validar_encerramento(resumo)
                            self._encerramento_confirmado_usb({"ensaio": resumo, "sucesso": sucesso,
                                                               "detalhe": detalhe, "origem": "STATUS"})
                        else:
                            self.em_teste = False
                            self.usb_aquisicao_estado = "parado"
                            self.status_teste.set("ESP32 ocioso; verificar resultado anterior")
                self._atualizar_controles_calibracao_usb()
                self._atualizar_controles_ensaio()
                self.atualizar_indicador_conexao("USB", "conectado")
                self.botao_status_usb.state(["!disabled"])
                self.usb_informacoes.set(
                    f"Dispositivo: {ident['dispositivo']}\n"
                    f"Firmware: {ident.get('firmware', '?')}\n"
                    f"Sessão: {ident['sessao']}\n"
                    f"Estado ESP: {status['estado']}\n"
                    f"Sensor: {'responde' if status.get('sensor', {}).get('respondendo') else 'não responde'}\n"
                    f"Tara: {'pronta' if status.get('tara', {}).get('pronta') else 'não pronta'} | "
                    f"Calibração: {'pronta' if status.get('calibracao', {}).get('pronta_para_uso') else 'não pronta'}"
                )
                if self.usb_aquisicao_estado == "parado" and self.usb_ensaio_resumo is None:
                    self.feedback.set(f"STATUS de {evento['porta']}: {status['estado']}. Início disponível apenas com calibração/tara válidas.")
            elif tipo == "operacao_iniciada":
                self.feedback.set(f"{evento['comando']} enviado; aguardando ESP32 (ID {evento['id']}).")
            elif tipo == "tara_aceita":
                self.feedback.set("TARA aceita; aguardando TARA_CONCLUIDA/TARA_FALHOU do ESP32.")
            elif tipo == "calibracao_consultada":
                self.feedback.set("CONSULTAR_CALIBRACAO recebido; conferindo STATUS operacional.")
            elif tipo == "operacao_resultado":
                resultado = evento["resultado"]
                if evento["comando"] != "FINALIZAR" or self.usb_ensaio_resumo is None:
                    self.feedback.set(f"{evento['comando']}: {resultado}. Conferindo STATUS...")
                if resultado != "concluido":
                    origem = "Aquisição USB" if evento["comando"] in ("INICIAR", "FINALIZAR") else "Calibração USB"
                    self.registrar_erro(origem, f"{evento['comando']}: {resultado}. {evento['descricao']}", nivel="AVISO")
                    if evento["comando"] == "INICIAR":
                        self._estado_ensaio_incerto("INICIAR sem confirmação; aguardando STATUS")
            elif tipo == "operacao_reconciliada":
                if evento["comando"] == "CONFIGURAR_CALIBRACAO":
                    p = self.usb_perfil_em_envio
                    cal = evento.get("status", {}).get("calibracao", {})
                    if (evento["resultado"] == "concluido" and p is not None
                            and isinstance(cal, dict) and cal.get("configurada") is True
                            and cal.get("coeficiente") == p.coeficiente):
                        self.usb_perfil_aplicado = p
                    self.usb_perfil_em_envio = None
                self.usb_operacao_pendente = None
                self._atualizar_controles_calibracao_usb()
                resultado = evento["resultado"]
                if evento["comando"] != "FINALIZAR" or self.usb_ensaio_resumo is None:
                    if resultado == "concluido":
                        self.feedback.set(f"{evento['comando']} confirmado pelo ESP32; estado atualizado por STATUS.")
                    else:
                        self.feedback.set(f"{evento['comando']}: {resultado}. Consulte log e estado atual do ESP32.")
            elif tipo == "operacao_bloqueada":
                if evento["comando"] == "CONFIGURAR_CALIBRACAO":
                    self.usb_perfil_em_envio = None
                if evento["comando"] == "INICIAR":
                    self.usb_aquisicao_estado = "parado"
                if evento["comando"] == "FINALIZAR":
                    self.usb_aquisicao_estado = "ativo"
                self._atualizar_controles_ensaio()
                self.usb_operacao_pendente = None
                self._atualizar_controles_calibracao_usb()
                self.feedback.set(f"{evento['comando']} não enviado: {evento['motivo']}")
                self.registrar_erro("USB", f"{evento['comando']} bloqueado: {evento['motivo']}", nivel="AVISO")
            elif tipo == "operacao_interrompida":
                if evento["comando"] in ("INICIAR", "FINALIZAR"):
                    self._estado_ensaio_incerto("Operação de aquisição interrompida")
                self.usb_operacao_pendente = None
                self._atualizar_controles_calibracao_usb()
                self.registrar_erro("Calibração USB", f"{evento['comando']} interrompido: {evento['motivo']}", nivel="AVISO")
            elif tipo == "inicio_aceito":
                if isinstance(evento["ensaio"].get("id"), str) and not self.usb_ensaio_id:
                    self.usb_ensaio_id = evento["ensaio"]["id"]
                if self.usb_aquisicao_estado not in ("ativo", "finalizando", "parado"):
                    self.usb_aquisicao_estado = "preparando"
                    self.status_teste.set("PREPARANDO: aguardando primeira amostra gravada")
                    self.feedback.set("INICIAR aceito; aguardando AQUISICAO_INICIADA ou STATUS.")
                    self._atualizar_controles_ensaio()
            elif tipo == "ensaio_preparando":
                if isinstance(evento["ensaio"].get("id"), str):
                    self.usb_ensaio_id = evento["ensaio"]["id"]
                self.usb_aquisicao_estado = "preparando"
                self.em_teste = False
                self.status_teste.set("PREPARANDO no ESP32")
                self._atualizar_controles_ensaio()
            elif tipo == "ensaio_iniciado":
                self._inicio_confirmado_usb(evento["ensaio"])
            elif tipo == "amostra_usb":
                if self.usb_aquisicao_estado == "ativo" and self.amostras_usb.adicionar(evento["mensagem"]):
                    self.tempo_texto.set(formatar_tempo(self.amostras_usb.ultimo_tempo_ms / 1000))
                    self._agendar_grafico_usb()
            elif tipo == "ensaio_encerrado":
                self._encerramento_confirmado_usb(evento)
            elif tipo == "ensaio_incerto":
                self._estado_ensaio_incerto(evento["motivo"])
            elif tipo == "aviso":
                self.registrar_erro("USB/JSON", evento["mensagem"], nivel="AVISO")
            elif tipo == "erro_esp":
                self.registrar_erro("ESP32/USB", f"{evento['codigo']}: {evento['descricao']}")
                self.feedback.set(f"Erro do ESP32: {evento['codigo']} (consulte o log).")
            elif tipo == "falha":
                self.registrar_erro("USB/Serial", evento["mensagem"])
                self.feedback.set(f"Falha USB: {evento['mensagem']}")
                self.usb_informacoes.set(f"Falha USB: {evento['mensagem']}")
            elif tipo == "desconectado":
                self.aba_memoria_real.invalidar_sessao()
                self._estado_ensaio_incerto("USB desconectado")
                self.usb_pronto = False
                self.usb_status_real = None
                self.usb_operacao_pendente = None
                self.usb_perfil_aplicado = None
                self.usb_perfil_em_envio = None
                self.usb_calibracao_texto.set("ESP32 desconectado; estado de calibração/tara desconhecido.")
                self._atualizar_controles_calibracao_usb()
                self.atualizar_indicador_conexao("USB", "erro" if evento["falha"] else "desconectado")
                self.botao_conectar_usb.state(["!disabled"])
                self.botao_desconectar_usb.state(["disabled"])
                self.botao_portas_usb.state(["!disabled"])
                self.botao_status_usb.state(["disabled"])
                self.seletor_usb.state(["!disabled", "readonly"])
                if not evento["falha"]:
                    self.usb_informacoes.set("USB desconectado.")
                self._atualizar_controles_ensaio()
        self._usb_after = self.after(100, self._processar_eventos_usb)

    def abrir_calibracao(self, editor=False):
        self.abas.select(self.aba_calibracao)
        if editor:
            self.aba_calibracao.abrir_editor()
        else:
            self.aba_calibracao.voltar_aos_perfis()

    def carregar_perfil(self, perfil):
        """Seleciona os valores para a interface, sem enviar comandos ao ESP32."""
        if self.em_teste:
            return False
        self.perfil_carregado = perfil
        self.perfil_texto.set(f"Perfil na interface: {perfil.nome} (não enviado ao ESP32)")
        self._atualizar_controles_calibracao_usb()
        return True

    def perfil_foi_salvo(self, perfil):
        if self.perfil_carregado and self.perfil_carregado.identificador == perfil.identificador:
            self.perfil_carregado = None
            self.perfil_texto.set("Perfil alterado: carregue novamente")
            self._atualizar_controles_calibracao_usb()

    def perfil_foi_excluido(self, identificador):
        if self.perfil_carregado and self.perfil_carregado.identificador == identificador:
            self.perfil_carregado = None
            self.perfil_texto.set("Perfil na interface: nenhum")
            self._atualizar_controles_calibracao_usb()

    def abrir_memoria(self):
        self.abas.select(self.memoria_container)
        self.subabas_memoria.select(self.aba_memoria_real)

    @staticmethod
    def _mudar_foco(widget, direcao):
        destino = widget.tk_focusNext() if direcao > 0 else widget.tk_focusPrev()
        destino.focus_set()
        return "break"

    def abrir_calendario(self):
        if self._calendario is not None and self._calendario.winfo_exists():
            self._calendario.lift()
            return
        self._calendario = Calendario(
            self, self.data_teste, self._selecionar_data, self.botao_data
        )

    def _selecionar_data(self, valor):
        self.data_teste = valor
        self.data_texto.set(f"{valor:%d/%m/%Y}")

    def _iniciar_teste(self):
        if (not self.usb_pronto or self.usb_aquisicao_estado != "parado"
                or self.usb_operacao_pendente is not None):
            self.feedback.set("Aguarde USB e STATUS; não há condição de iniciar.")
            return
        motivo = permitir_inicio(self.usb_status_real)
        if motivo:
            self.feedback.set(motivo)
            return
        perfil = self.usb_perfil_aplicado
        campos = {
            "nome": self.nome_teste.get().strip(),
            "data": self.data_teste.isoformat(),
            "observacoes": self.observacoes.get("1.0", "end-1c"),
            "celula_id": perfil.celula if perfil else "",
            "perfil_id": perfil.identificador if perfil else "",
        }
        try:
            metadados = validar_metadados(campos)
        except ValueError as erro:
            self.feedback.set(f"INICIAR não enviado: {erro}")
            self.registrar_erro("Aquisição USB", str(erro), nivel="AVISO")
            return
        if not messagebox.askyesno(
            "Iniciar ensaio no ESP32",
            "O ESP32 gravará as amostras no LittleFS independente da conexão USB.\n"
            "O coeficiente pode ser apenas provisório e NÃO representa calibração metrológica.\n"
            "Perfil não confirmado neste boot será omitido dos metadados.\n\n"
            "Confirma ensaio benigno sem motor ou ignição conectados?", parent=self):
            return
        self.usb_aquisicao_estado = "solicitado"
        self.usb_ensaio_resumo = None
        self.usb_ensaio_id = None
        self.tempo_texto.set("00:00.0")
        self.status_teste.set("INICIAR enviado; aguardando confirmação")
        self.feedback.set("Aguardando aceitação e primeira amostra gravada pelo ESP32.")
        self._atualizar_controles_ensaio()
        self._atualizar_controles_calibracao_usb()
        self.comunicacao_usb.iniciar_ensaio(metadados)

    def _parar_teste(self):
        if not self.usb_pronto or self.usb_aquisicao_estado != "ativo":
            return
        self.usb_aquisicao_estado = "finalizando"
        self.status_teste.set("FINALIZAR solicitado; aguardando fechamento ESP32")
        self.feedback.set("Aguardando ENSAIO_ENCERRADO e fechamento_confirmado; gravação segue no ESP32.")
        self._atualizar_controles_ensaio()
        self.comunicacao_usb.finalizar_ensaio()

    def _atualizar_cronometro(self):
        """USB 03: exibe apenas tempo real informado no protocolo, sem relógio simulado."""
        self.tempo_texto.set(formatar_tempo(self.amostras_usb.ultimo_tempo_ms / 1000))

    def _agendar_grafico_usb(self):
        if self._grafico_after is None:
            self._grafico_after = self.after(180, self._desenhar_grafico_usb)

    def _desenhar_grafico_usb(self):
        self._grafico_after = None
        canvas = self.canvas_grafico
        canvas.delete("dados")
        pontos = self.amostras_usb.pontos_para_grafico()
        if not pontos:
            canvas.itemconfigure(self._aviso_grafico, state="normal")
            return
        canvas.itemconfigure(self._aviso_grafico, state="hidden")
        largura, altura = canvas.winfo_width(), canvas.winfo_height()
        if largura < 150 or altura < 100:
            return
        c = self.cores
        esquerda, direita, topo, base = 58, largura - 18, 35, altura - 38
        tmax = max(1, max(t for t, _ in pontos))
        ymin = min(0, *(v for _, v in pontos))
        ymax = max(0, *(v for _, v in pontos))
        margem = max(1, (ymax - ymin) * 0.15)
        ymin -= margem
        ymax += margem
        def xy(p):
            t, valor = p
            return (esquerda + (direita - esquerda) * t / tmax,
                    base - (base - topo) * (valor - ymin) / (ymax - ymin))
        for n in range(5):
            fracao = n / 4
            y = topo + fracao * (base - topo)
            v = ymax - fracao * (ymax - ymin)
            canvas.create_line(esquerda, y, direita, y, fill=c["borda"], tags="dados")
            canvas.create_text(esquerda - 5, y, text=f"{v:.2g}", anchor="e", fill=c["secundario"],
                               font=(self.fonte, 8), tags="dados")
            t = fracao * tmax
            x = esquerda + fracao * (direita - esquerda)
            canvas.create_text(x, base + 12, text=f"{t:.1f}", fill=c["secundario"],
                               font=(self.fonte, 8), tags="dados")
        canvas.create_text(esquerda, 13, text="Leituras do ESP (kgf NÃO calibrado)", anchor="w",
                           fill=c["motor"], font=(self.fonte, 9, "bold"), tags="dados")
        canvas.create_text(direita, altura - 8, text="Tempo ESP32 (s)", anchor="e",
                           fill=c["secundario"], font=(self.fonte, 8), tags="dados")
        coords = [valor for ponto in pontos for valor in xy(ponto)]
        if len(coords) >= 4:
            canvas.create_line(*coords, fill=c["curva"], width=2, tags="dados")
        else:
            x, y = coords
            canvas.create_oval(x-3, y-3, x+3, y+3, fill=c["curva"], outline="", tags="dados")

    def _limpar_grafico(self):
        """Remove apenas o desenho; não interfere no firmware nem nos arquivos."""
        if self.usb_aquisicao_estado != "parado":
            self.feedback.set("Não limpe o gráfico durante uma aquisição em andamento.")
            return
        self.canvas_grafico.delete("dados")
        self.canvas_grafico.itemconfigure(self._aviso_grafico, state="normal")
        self.feedback.set("Visualização limpa; ensaios no ESP32 permanecem intactos.")

    def _solicitar_inicio_motor(self):
        """USB04: ignição não disponível. Nenhum acionamento elétrico ou comando USB."""
        self.feedback.set("Ignição indisponível neste protótipo; motor fisicamente desconectado.")

    def _confirmar_inicio_motor(self):
        """Conclusão da confirmação visual; não contém comando de ignição."""
        self.feedback.set("Início do motor confirmado em demonstração. Nenhum comando enviado.")

    def _mostrar_previa(self, acao):
        """Resposta demonstrativa: não salva, transmite, calibra ou aciona motor."""
        aviso = tk.Toplevel(self)
        aviso.withdraw()
        aviso.title(acao)
        aviso.transient(self)
        aviso.resizable(False, False)
        aviso.configure(background=self.cores["superficie"])
        corpo = ttk.Frame(aviso, style="Painel.TFrame", padding=22)
        corpo.grid(sticky="nsew")
        ttk.Label(corpo, text=acao, style="Secao.TLabel").grid(sticky="w")
        texto = (
            "Prévia da interface. Este botão ainda não executa a ação.\n\n"
            "Nenhum comando é enviado à bancada."
        )
        ttk.Label(
            corpo, text=texto, style="Campo.TLabel", wraplength=330, justify="left"
        ).grid(row=1, column=0, sticky="w", pady=(12, 18))
        botao = ttk.Button(corpo, text="Entendi", style="Primario.TButton", command=aviso.destroy)
        botao.grid(row=2, column=0, sticky="e")
        aviso.bind("<Escape>", lambda evento: aviso.destroy())
        aviso.update_idletasks()
        x = max(0, self.winfo_rootx() + (self.winfo_width() - aviso.winfo_reqwidth()) // 2)
        y = max(0, self.winfo_rooty() + (self.winfo_height() - aviso.winfo_reqheight()) // 2)
        aviso.geometry(f"+{x}+{y}")
        aviso.deiconify()
        aviso.wait_visibility()
        aviso.grab_set()
        botao.focus_set()

    def aplicar_tema(self):
        """Atualiza as cores sem recriar a janela ou seus componentes."""
        cores = TEMAS[self.tema.get()]
        self.cores = cores
        self.configure(background=cores["fundo"])
        self.estilo.configure("Fundo.TFrame", background=cores["fundo"])
        self.estilo.configure(
            "Titulo.TLabel",
            background=cores["fundo"],
            foreground=cores["texto"],
            font=(self.fonte, 22, "bold"),
        )
        self.estilo.configure(
            "Secundario.TLabel",
            background=cores["fundo"],
            foreground=cores["secundario"],
            font=(self.fonte, 10),
        )
        self.estilo.configure(
            "TituloCompacto.TLabel", background=cores["fundo"], foreground=cores["texto"],
            font=(self.fonte, 18, "bold"),
        )
        self.estilo.configure(
            "Tema.TRadiobutton",
            font=(self.fonte, 10),
            anchor="center",
            padding=(10, 8),
            borderwidth=1,
            relief="flat",
            background=cores["botao"],
            foreground=cores["texto"],
            bordercolor=cores["borda"],
            lightcolor=cores["borda"],
            darkcolor=cores["borda"],
            focuscolor=cores["foco"],
        )
        self.estilo.map(
            "Tema.TRadiobutton",
            background=[
                ("selected", "active", cores["destaque_hover"]),
                ("selected", cores["destaque"]),
                ("active", cores["hover"]),
            ],
            foreground=[("selected", "#FFFFFF")],
            bordercolor=[
                ("focus", cores["foco"]),
                ("selected", cores["destaque"]),
                ("active", cores["secundario"]),
            ],
            lightcolor=[("selected", cores["destaque"])],
            darkcolor=[("selected", cores["destaque"])],
        )
        self.area_principal.configure(
            background=cores["superficie"],
            highlightbackground=cores["borda"],
            highlightcolor=cores["borda"],
        )
        self._estilizar_painel(cores)
        self.canvas_grafico.configure(background=cores["superficie"])
        self.canvas_grafico.itemconfigure(self._aviso_grafico, fill=cores["secundario"])
        if self.amostras_usb.registros:
            self._agendar_grafico_usb()
        self.estilo.configure(
            "Bancada.TNotebook", background=cores["fundo"], borderwidth=0,
            bordercolor=cores["borda"], lightcolor=cores["borda"], darkcolor=cores["borda"],
        )
        self.estilo.configure(
            "Bancada.TNotebook.Tab", background=cores["botao"], foreground=cores["secundario"],
            font=(self.fonte, 10), padding=(16, 9), borderwidth=0,
            bordercolor=cores["borda"], lightcolor=cores["borda"], darkcolor=cores["borda"],
        )
        self.estilo.map(
            "Bancada.TNotebook.Tab",
            background=[("selected", cores["superficie"]), ("active", cores["hover"])],
            foreground=[("selected", cores["texto"])],
        )
        self.aba_memoria.aplicar_tema(cores)
        self.aba_calibracao.aplicar_tema(cores)
        if self._janela_log is not None and self._janela_log.winfo_exists():
            self._janela_log.aplicar_tema(cores)

    def _estilizar_painel(self, cores):
        estilo = self.estilo
        estilo.configure("Painel.TFrame", background=cores["superficie"])
        for nome, tamanho, cor, peso in (
            ("Secao.TLabel", 13, "texto", "bold"),
            ("Campo.TLabel", 10, "texto", "normal"),
            ("Discreto.TLabel", 9, "secundario", "normal"),
        ):
            estilo.configure(
                nome, background=cores["superficie"], foreground=cores[cor],
                font=(self.fonte, tamanho, peso),
            )
        estilo.configure(
            "Porta.TCombobox", fieldbackground=cores["campo"], foreground=cores["texto"],
            background=cores["botao"], arrowcolor=cores["texto"], padding=(6, 6),
        )
        estilo.map(
            "Porta.TCombobox", fieldbackground=[("readonly", cores["campo"])],
            foreground=[("readonly", cores["texto"])],
        )
        estilo.configure(
            "Campo.TEntry", fieldbackground=cores["campo"], foreground=cores["texto"],
            insertcolor=cores["texto"], bordercolor=cores["borda"],
            lightcolor=cores["borda"], darkcolor=cores["borda"],
            padding=(8, 8), font=(self.fonte, 10),
            selectbackground=cores["destaque"], selectforeground="#FFFFFF",
        )
        estilo.map(
            "Campo.TEntry", fieldbackground=[("readonly", cores["campo"])],
            foreground=[("readonly", cores["texto"])],
            bordercolor=[("focus", cores["foco"])],
        )
        # Entry utiliza a opção font do próprio widget, além do estilo.
        self.entrada_nome.configure(font=(self.fonte, 10))
        self.campo_data.configure(font=(self.fonte, 10))
        for nome in ("Acao.TButton", "Primario.TButton", "Motor.TButton", "Dia.TButton", "DiaSelecionado.TButton", "DiaHoje.TButton"):
            primario = nome in ("Primario.TButton", "DiaSelecionado.TButton")
            motor = nome == "Motor.TButton"
            fundo = cores["destaque"] if primario else cores["botao"]
            texto = "#FFFFFF" if primario else cores["motor"] if motor else cores["texto"]
            hover = cores["destaque_hover"] if primario else cores["motor_hover"] if motor else cores["hover"]
            borda = cores["motor"] if motor else cores["destaque"] if primario else cores["borda"]
            estilo.configure(
                nome, font=(self.fonte, 10), padding=(8, 8), relief="flat", borderwidth=1,
                background=fundo, foreground=texto, bordercolor=borda,
                lightcolor=borda, darkcolor=borda, focuscolor=cores["foco"], anchor="center",
            )
            estilo.map(
                nome,
                background=[("disabled", cores["superficie"]), ("active", hover)],
                foreground=[("disabled", cores["desativado"])],
                bordercolor=[("disabled", cores["borda"]), ("focus", cores["foco"])],
                lightcolor=[("disabled", cores["borda"])],
                darkcolor=[("disabled", cores["borda"])],
            )
        for nome in ("Dia.TButton", "DiaSelecionado.TButton", "DiaHoje.TButton"):
            estilo.configure(nome, padding=(2, 5))
        estilo.configure("DiaHoje.TButton", font=(self.fonte, 10, "underline"))
        estilo.configure("Painel.TSeparator", background=cores["borda"])
        estilo.configure(
            "Painel.Vertical.TScrollbar", troughcolor=cores["superficie"],
            background=cores["borda"], bordercolor=cores["superficie"],
            arrowcolor=cores["secundario"], lightcolor=cores["borda"],
            darkcolor=cores["borda"], arrowsize=12,
        )
        estilo.map("Painel.Vertical.TScrollbar", background=[("active", cores["secundario"])])
        self.painel_esquerdo.aplicar_tema(cores)
        self.observacoes.configure(
            background=cores["campo"], foreground=cores["texto"], insertbackground=cores["texto"],
            selectbackground=cores["destaque"], selectforeground="#FFFFFF",
            highlightbackground=cores["borda"], highlightcolor=cores["foco"],
        )
        self._icone_calendario = self._desenhar_icone_calendario(cores["texto"])
        self.botao_data.configure(image=self._icone_calendario)
        self.moldura_motor.configure(background=cores["motor_borda"])
        estilo.configure("Motor.TButton", background=cores["motor_fundo"], font=(self.fonte, 10, "bold"))
        estilo.configure("Cronometro.TLabel", background=cores["superficie"], foreground=cores["texto"], font=(self.fonte, 24, "bold"))
        estilo.configure("TituloMotor.TLabel", background=cores["superficie"], foreground=cores["motor"], font=(self.fonte, 15, "bold"))
        for nome, cor in (("Desconectado.TLabel", "secundario"), ("Conectado.TLabel", "conectado"), ("ErroConexao.TLabel", "motor")):
            estilo.configure(nome, background=cores["superficie"], foreground=cores[cor], font=(self.fonte, 9))
        estilo.configure(
            "Confirmacao.TCheckbutton", background=cores["superficie"], foreground=cores["texto"],
            font=(self.fonte, 10), padding=4, focuscolor=cores["foco"],
            indicatorbackground=cores["campo"], indicatorforeground=cores["texto"],
        )
        estilo.map(
            "Confirmacao.TCheckbutton", background=[("active", cores["superficie"])],
            indicatorbackground=[("selected", cores["destaque"])],
            indicatorforeground=[("selected", "#FFFFFF")],
        )
        estilo.configure(
            "ConfirmarMotor.TButton", font=(self.fonte, 10, "bold"), padding=(10, 9),
            background=cores["confirmar_motor"], foreground="#FFFFFF", borderwidth=1,
            bordercolor=cores["confirmar_motor"], lightcolor=cores["confirmar_motor"],
            darkcolor=cores["confirmar_motor"], focuscolor=cores["foco"],
        )
        estilo.map(
            "ConfirmarMotor.TButton",
            background=[("disabled", cores["botao"]), ("active", cores["confirmar_motor_hover"])],
            foreground=[("disabled", cores["desativado"])],
            bordercolor=[("disabled", cores["borda"]), ("focus", cores["foco"])],
            lightcolor=[("disabled", cores["borda"])], darkcolor=[("disabled", cores["borda"])],
        )

    def _desenhar_icone_calendario(self, cor):
        """Ícone simples, sem arquivos externos ou dependência de emoji."""
        imagem = tk.PhotoImage(master=self, width=22, height=18)
        for retangulo in ((2, 4, 17, 6), (2, 15, 17, 17), (2, 4, 4, 17), (15, 4, 17, 17), (5, 1, 7, 6), (12, 1, 14, 6), (3, 8, 16, 9), (6, 11, 8, 13), (11, 11, 13, 13)):
            imagem.put(cor, to=retangulo)
        return imagem

    def _posicionar_janela(self):
        """Escolhe um tamanho inicial que deixa espaço nas telas de notebook."""
        largura_tela = self.winfo_screenwidth()
        altura_tela = self.winfo_screenheight()
        largura = max(640, min(1100, largura_tela - 80))
        altura = max(420, min(700, altura_tela - 120))
        x = max(0, (largura_tela - largura) // 2)
        y = max(0, (altura_tela - altura) // 2 - 20)
        self.geometry(f"{largura}x{altura}+{x}+{y}")

    def _ao_redimensionar(self, evento):
        if evento.widget is self:
            self._agendar_layout()

    def _agendar_layout(self):
        if self._ajuste_pendente is None:
            self._ajuste_pendente = self.after_idle(self._ajustar_layout)

    def _ajustar_layout(self):
        """Reorganiza o cabeçalho; o grid expande o restante da janela."""
        self._ajuste_pendente = None
        largura = self.winfo_width()
        margem = 16 if largura < 800 else 28
        if margem != self._margem_atual:
            self.conteudo.configure(padding=margem)
            self._margem_atual = margem

        baixo = self.winfo_height() < 540
        if baixo != self._cabecalho_baixo:
            self._cabecalho_baixo = baixo
            self.titulo.configure(style="TituloCompacto.TLabel" if baixo else "Titulo.TLabel")
            self.abas.grid_configure(pady=(10 if baixo else 18, 0))
            if baixo:
                self.subtitulo.grid_remove()
            else:
                self.subtitulo.grid()

        largura_necessaria = (
            self.bloco_titulo.winfo_reqwidth()
            + self.seletor_tema.winfo_reqwidth()
            + 28
        )
        compacto = largura - 2 * margem < largura_necessaria
        if compacto != self._layout_compacto:
            self._layout_compacto = compacto
            if compacto:
                self.seletor_tema.grid_configure(
                    row=1, column=0, sticky="w", padx=0, pady=(18, 0)
                )
            else:
                self.seletor_tema.grid_configure(
                    row=0, column=1, sticky="e", padx=(28, 0), pady=0
                )
        disponivel = self.area_principal.winfo_width() - 34
        necessario = self.bloco_cronometro.winfo_reqwidth() + self.bloco_conexoes.winfo_reqwidth() + 24
        empilhar = disponivel < necessario
        if empilhar != self._resumo_compacto:
            self._resumo_compacto = empilhar
            if empilhar:
                self.bloco_conexoes.grid_configure(row=1, column=0, sticky="w", padx=0, pady=(12, 0))
            else:
                self.bloco_conexoes.grid_configure(row=0, column=1, sticky="ne", padx=(24, 0), pady=0)
        self.rotulo_feedback.configure(wraplength=max(80, disponivel))

    def _fechar(self):
        if self.usb_aquisicao_estado in ("solicitado", "preparando", "ativo", "finalizando", "incerto"):
            if not messagebox.askyesno(
                "Fechar interface durante ensaio",
                "O estado da aquisição não está confirmado como encerrado.\n"
                "Fechar esta janela NÃO envia FINALIZAR e NÃO interrompe o LittleFS no ESP32.\n\n"
                "Deseja realmente fechar sem confirmar o encerramento?", parent=self):
                return
        self.aba_calibracao.confirmar_saida(self._encerrar)

    def _encerrar(self):
        if self._cronometro_after is not None:
            self.after_cancel(self._cronometro_after)
        if self._grafico_after is not None:
            self.after_cancel(self._grafico_after)
        if self._ajuste_pendente is not None:
            self.after_cancel(self._ajuste_pendente)
        if self._log_after is not None:
            self.after_cancel(self._log_after)
        if self._usb_after is not None:
            self.after_cancel(self._usb_after)
        self.comunicacao_usb.encerrar()
        self.destroy()


if __name__ == "__main__":
    BancadaApp().mainloop()
