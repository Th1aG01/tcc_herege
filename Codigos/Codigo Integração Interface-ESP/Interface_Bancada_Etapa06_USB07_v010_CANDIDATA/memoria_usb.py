"""USB 04/05 — painel REAL de leitura LittleFS, separado da memória demonstrativa."""
import tkinter as tk
from queue import Empty, Queue
from threading import Thread
from tkinter import ttk, filedialog, messagebox

from envio_lora import elegivel, radio_livre, texto_transferencia
from catalogo_usb import exportar_csv, exportar_json
from exportacao_excel import exportar_xlsx


class AbaMemoriaUSB(ttk.Frame):
    """Só usa eventos/intenções; I/O UART é exclusivo de ComunicacaoUSB."""

    def __init__(self, parent, app):
        super().__init__(parent, style="Painel.TFrame", padding=12)
        self.app = app
        self.itens = {}
        self.detalhe = None
        self.recuperacao = None
        self.busy = False
        self._exportando = False
        self._retorno_exportacao = Queue()
        self.pronto = False
        self.transferencia = None
        self.pedido_lora = False
        self.geracao_usb = 0
        self._id_selecionado = None
        self._detalhes_obsoletos = False
        self.estado = tk.StringVar(self, value="Conecte o ESP32 e consulte o catálogo.")
        self.espaco = tk.StringVar(self, value="LittleFS: espaço ainda não consultado")
        self.metadados = tk.StringVar(self, value="Selecione um ensaio para consultar os metadados.")
        self.busca_texto = tk.StringVar(self)
        self.total_visivel = tk.StringVar(self, value="Nenhum ensaio listado")
        self.resumo_amostras = tk.StringVar(self, value="Selecione um ensaio e recupere as amostras para visualizar os registros.")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Memória real do ESP32 · LittleFS", style="Secao.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 7))
        acoes = ttk.Frame(self, style="Painel.TFrame")
        acoes.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        for c in range(4):
            acoes.columnconfigure(c, weight=1)
        self.botao_listar = ttk.Button(acoes, text="Atualizar catálogo", command=self.listar, style="Primario.TButton")
        self.botao_listar.grid(row=0, column=0, sticky="ew", padx=2)
        self.botao_espaco = ttk.Button(acoes, text="Consultar espaço", command=self.consultar_espaco, style="Acao.TButton")
        self.botao_espaco.grid(row=0, column=1, sticky="ew", padx=2)
        self.botao_detalhe = ttk.Button(acoes, text="Ver detalhes", command=self.consultar_detalhes, style="Acao.TButton")
        self.botao_detalhe.grid(row=0, column=2, sticky="ew", padx=2)
        self.botao_recuperar = ttk.Button(acoes, text="Recuperar amostras", command=self.recuperar, style="Acao.TButton")
        self.botao_recuperar.grid(row=0, column=3, sticky="ew", padx=2)

        # Uma tabela por visualização, em vez de duas tabelas pequenas competindo
        # pela mesma altura. Os Treeviews são preservados para a integração USB.
        self.visualizacao = ttk.Notebook(self, style="Bancada.TNotebook")
        self.visualizacao.grid(row=2, column=0, sticky="nsew")
        self.pagina_catalogo = ttk.Frame(self.visualizacao, style="Painel.TFrame", padding=(2, 8, 2, 2))
        self.pagina_catalogo.columnconfigure(0, weight=1)
        self.pagina_catalogo.rowconfigure(1, weight=1)
        self.visualizacao.add(self.pagina_catalogo, text="Catálogo de ensaios")
        self.pagina_amostras = ttk.Frame(self.visualizacao, style="Painel.TFrame", padding=(2, 8, 2, 2))
        self.pagina_amostras.columnconfigure(0, weight=1)
        self.pagina_amostras.rowconfigure(1, weight=1)
        self.visualizacao.add(self.pagina_amostras, text="Amostras recuperadas")
        self.pagina_informacoes = ttk.Frame(self.visualizacao, style="Painel.TFrame", padding=(12, 12))
        self.pagina_informacoes.columnconfigure(0, weight=1)
        self.visualizacao.add(self.pagina_informacoes, text="Detalhes e espaço")

        self.pagina_lora = ttk.Frame(self.visualizacao, style="Painel.TFrame", padding=10)
        self.visualizacao.add(self.pagina_lora, text="Transferência LoRa")
        self.texto_lora = tk.StringVar(self, value="Nenhuma transferência consultada.")
        ttk.Label(self.pagina_lora, textvariable=self.texto_lora, justify="left",
                  style="Campo.TLabel", wraplength=550).grid(row=0, column=0, columnspan=2, sticky="w")
        self.botao_consultar_lora = ttk.Button(self.pagina_lora, text="Consultar envio",
                                              command=lambda: self.controlar_lora("CONSULTAR_ENVIO"))
        self.botao_consultar_lora.grid(row=1, column=0, padx=2, pady=8)
        self.botao_cancelar_lora = ttk.Button(self.pagina_lora, text="Cancelar envio",
                                             command=lambda: self.controlar_lora("CANCELAR"))
        self.botao_cancelar_lora.grid(row=1, column=1, padx=2, pady=8)

        filtro = ttk.Frame(self.pagina_catalogo, style="Painel.TFrame")
        filtro.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        filtro.columnconfigure(1, weight=1)
        ttk.Label(filtro, text="Buscar ID / nome:", style="Discreto.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.campo_busca = ttk.Entry(filtro, textvariable=self.busca_texto, style="Campo.TEntry")
        self.campo_busca.grid(row=0, column=1, sticky="ew")
        self.botao_transmitir = ttk.Button(filtro, text="Transmitir ensaio por LoRa",
                                         command=self.transmitir_lora, style="Acao.TButton")
        self.botao_transmitir.grid(row=0, column=3, padx=(6, 0))
        self.campo_busca.bind("<Escape>", lambda _evento: self.busca_texto.set(""))
        ttk.Label(filtro, textvariable=self.total_visivel, style="Discreto.TLabel").grid(
            row=0, column=2, sticky="e", padx=(12, 0))
        self.busca_texto.trace_add("write", lambda *_: self._filtrar_catalogo())

        lista = ttk.Frame(self.pagina_catalogo, style="Painel.TFrame")
        lista.grid(row=1, column=0, sticky="nsew")
        lista.grid_propagate(False)  # não impor a largura solicitada pelo Treeview ao notebook
        lista.columnconfigure(0, weight=1)
        lista.rowconfigure(0, weight=1)
        self.tabela = ttk.Treeview(lista, columns=("condicao", "formato", "qtd", "nome"),
                                  show="tree headings", selectmode="browse", style="Memoria.Treeview", height=10)
        self.tabela.heading("#0", text="ID no ESP32")
        self.tabela.column("#0", width=235, minwidth=170, stretch=True)
        for coluna, label, largura in (("condicao", "Condição", 125), ("formato", "Formato", 80),
                                       ("qtd", "Slots", 80), ("nome", "Nome declarado", 240)):
            self.tabela.heading(coluna, text=label)
            self.tabela.column(coluna, width=largura, minwidth=65, stretch=coluna == "nome")
        self.tabela.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(lista, orient="vertical", command=self.tabela.yview)
        sb.grid(row=0, column=1, sticky="ns")
        sh = ttk.Scrollbar(lista, orient="horizontal", command=self.tabela.xview)
        sh.grid(row=1, column=0, sticky="ew")
        self.tabela.configure(yscrollcommand=sb.set, xscrollcommand=sh.set)
        self.tabela.bind("<<TreeviewSelect>>", self._selecionar)
        self.tabela.bind("<Double-1>", lambda _evento: self.consultar_detalhes())

        ttk.Label(self.pagina_informacoes, text="Informações do ensaio e armazenamento",
                  style="Secao.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 14))
        ttk.Label(self.pagina_informacoes, text="Espaço LittleFS", style="Campo.TLabel").grid(
            row=1, column=0, sticky="w", pady=(0, 5))
        self.rotulo_espaco = ttk.Label(self.pagina_informacoes, textvariable=self.espaco,
                                      style="Discreto.TLabel", wraplength=1000, justify="left")
        self.rotulo_espaco.grid(row=2, column=0, sticky="ew", pady=(0, 18))
        ttk.Label(self.pagina_informacoes, text="Metadados do ensaio selecionado",
                  style="Campo.TLabel").grid(row=3, column=0, sticky="w", pady=(0, 5))
        self.rotulo_metadados = ttk.Label(self.pagina_informacoes, textvariable=self.metadados,
                                          style="Discreto.TLabel", wraplength=1000, justify="left")
        self.rotulo_metadados.grid(row=4, column=0, sticky="ew")
        self.pagina_informacoes.bind("<Configure>", self._ajustar_largura_textos)

        ttk.Label(self.pagina_amostras, textvariable=self.resumo_amostras, style="Discreto.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        sub = ttk.Frame(self.pagina_amostras, style="Painel.TFrame")
        sub.grid(row=1, column=0, sticky="nsew")
        sub.grid_propagate(False)
        sub.columnconfigure(0, weight=1)
        sub.rowconfigure(0, weight=1)
        self.amostras = ttk.Treeview(sub, columns=("indice", "validade", "tempo", "valor", "falha"),
                                    show="headings", style="Memoria.Treeview", height=12)
        for col, lbl, w in (("indice", "Índice", 80), ("validade", "CRC", 75),
                            ("tempo", "Tempo ESP32 (ms)", 145), ("valor", "Leitura (não calibrada)*", 210),
                            ("falha", "Diagnóstico", 260)):
            self.amostras.heading(col, text=lbl)
            self.amostras.column(col, width=w, minwidth=70, stretch=col == "falha")
        self.amostras.grid(row=0, column=0, sticky="nsew")
        sb2 = ttk.Scrollbar(sub, orient="vertical", command=self.amostras.yview)
        sb2.grid(row=0, column=1, sticky="ns")
        sh2 = ttk.Scrollbar(sub, orient="horizontal", command=self.amostras.xview)
        sh2.grid(row=1, column=0, sticky="ew")
        self.amostras.configure(yscrollcommand=sb2.set, xscrollcommand=sh2.set)

        baixo = ttk.Frame(self, style="Painel.TFrame")
        baixo.grid(row=3, column=0, sticky="ew", pady=(6, 2))
        for coluna in range(3):
            baixo.columnconfigure(coluna, weight=1)
        self.rotulo_estado = ttk.Label(baixo, textvariable=self.estado, style="Discreto.TLabel",
                                      justify="left", wraplength=1000)
        self.rotulo_estado.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.botao_csv = ttk.Button(baixo, text="Salvar CSV", command=lambda: self.salvar("csv"))
        self.botao_csv.grid(row=1, column=0, sticky="ew", padx=4, pady=(6, 0))
        self.botao_json = ttk.Button(baixo, text="Salvar JSON", command=lambda: self.salvar("json"))
        self.botao_json.grid(row=1, column=1, sticky="ew", padx=4, pady=(6, 0))
        self.botao_xlsx = ttk.Button(baixo, text="Salvar Excel", command=lambda: self.salvar("xlsx"))
        self.botao_xlsx.grid(row=1, column=2, sticky="ew", padx=4, pady=(6, 0))
        ttk.Label(self, text="* Leituras não calibradas; coeficiente nos metadados. Dados originais preservados.",
                  style="Discreto.TLabel").grid(row=4, column=0, sticky="w")
        self._atualizar_botoes()

    def _ajustar_largura_textos(self, evento):
        largura = max(260, evento.width - 16)
        self.rotulo_metadados.configure(wraplength=largura)
        self.rotulo_espaco.configure(wraplength=largura)
        self.rotulo_estado.configure(wraplength=largura)

    def _filtrar_catalogo(self):
        """Filtro apenas local; não consulta nem modifica arquivos do ESP32."""
        if not hasattr(self, "tabela"):
            return
        selecionado = self._selecionado()
        termo = self.busca_texto.get().strip().casefold()
        self.tabela.delete(*self.tabela.get_children())
        for ident, it in self.itens.items():
            campos = (str(ident), str(it.get("nome", "")), str(it.get("condicao", "")))
            if termo and not any(termo in campo.casefold() for campo in campos):
                continue
            self.tabela.insert("", "end", iid=ident, text=ident,
                              values=(it["condicao"], it["formato"],
                                      it["amostras_disponiveis"], it["nome"]))
        visiveis = len(self.tabela.get_children())
        self.total_visivel.set(f"{visiveis} de {len(self.itens)} ensaios")
        if selecionado and self.tabela.exists(selecionado):
            self.tabela.selection_set(selecionado)
        elif selecionado:
            # Mesmo comportamento de selecionar outro arquivo: não exportar
            # acidentalmente a recuperação vinculada a uma seleção oculta.
            self._selecionar()
        self._atualizar_botoes()

    def invalidar_sessao(self):
        """Não reutiliza catálogo remoto depois de reboot/queda de USB.

        Uma recuperação JÁ concluída permanece exportável como cópia local;
        parcial é descartada sem transformar lacunas em medições.
        """
        self.pronto = False
        self.busy = False
        self.geracao_usb += 1
        self.transferencia = None
        self.pedido_lora = False
        self.texto_lora.set("USB desconectado ou reiniciado. Aguardando o estado da bancada.")
        self.itens.clear()
        self.tabela.delete(*self.tabela.get_children())
        self._id_selecionado = None
        self._detalhes_obsoletos = False
        self.detalhe = None
        if self.recuperacao is None or not self.recuperacao.concluida:
            self.recuperacao = None
            self._limpar_amostras()
        self.total_visivel.set(f"0 de {len(self.itens)} ensaios")
        self.resumo_amostras.set("Recupere um ensaio completo para visualizar as amostras.")
        self.visualizacao.select(self.pagina_catalogo)
        self.metadados.set("Sessão mudou; atualize catálogo antes de nova consulta.")
        self.estado.set("Conexão reiniciada. Consulta remota inválida; arquivos do ESP32 preservados.")
        self._atualizar_botoes()

    def atualizar_estado(self, pronto, disponivel):
        self.pronto = bool(pronto and disponivel)
        self._atualizar_botoes()

    def _atualizar_botoes(self):
        livre = self.pronto and not self.busy and not self._exportando
        selecionado = self._selecionado() is not None
        for botao in (self.botao_listar, self.botao_espaco):
            botao.state(["!disabled"] if livre else ["disabled"])
        self.botao_detalhe.state(["!disabled"] if livre and selecionado else ["disabled"])
        item = self.itens.get(self._selecionado()) if selecionado else None
        ativa = (self.transferencia or {}).get("ativa", False)
        livre_lora = not self.pedido_lora and not ativa
        envio = (livre and livre_lora and elegivel(item)
                 and radio_livre(self.app.usb_status_real))
        self.botao_transmitir.state(["!disabled"] if envio else ["disabled"])
        controle = bool(self.app.usb_pronto and self.transferencia and not self.pedido_lora)
        self.botao_consultar_lora.state(["!disabled"] if controle else ["disabled"])
        self.botao_cancelar_lora.state(["!disabled"] if controle and ativa else ["disabled"])
        recuperavel = (item is not None and item.get("condicao") in ("concluido", "incompleto")
                       and item.get("em_uso") is False)
        self.botao_recuperar.state(["!disabled"] if livre and recuperavel and livre_lora else ["disabled"])
        exportavel = self.recuperacao is not None and self.recuperacao.concluida and not self.busy and not self._exportando
        for botao in (self.botao_csv, self.botao_json, self.botao_xlsx):
            botao.state(["!disabled"] if exportavel else ["disabled"])

    def _selecionado(self):
        ids = self.tabela.selection()
        return ids[0] if ids else None

    def _selecionar(self, _=None):
        novo = self._selecionado()
        if novo != self._id_selecionado:
            self._id_selecionado = novo
            self.recuperacao = None
            self.detalhe = None
            self.metadados.set("Selecione Ver detalhes ou Recuperar amostras.")
            self._limpar_amostras()
        self._atualizar_botoes()

    def _limpar_amostras(self):
        itens = self.amostras.get_children()
        if itens:
            self.amostras.delete(*itens)
        self.resumo_amostras.set("Selecione um ensaio e recupere as amostras para visualizar os registros.")

    def _iniciar(self, texto):
        self.busy = True
        self.estado.set(texto)
        self._atualizar_botoes()

    def listar(self):
        if not self.pronto or self.busy:
            return
        self._iniciar("Lendo páginas do catálogo...")
        self.app.comunicacao_usb.listar_ensaios()

    def consultar_espaco(self):
        if not self.pronto or self.busy:
            return
        self._iniciar("Consultando espaço LittleFS...")
        self.app.comunicacao_usb.consultar_espaco()

    def consultar_detalhes(self):
        ident = self._selecionado()
        if ident is None or not self.pronto or self.busy:
            return
        self._iniciar(f"Consultando metadados de {ident}...")
        self.app.comunicacao_usb.consultar_ensaio(ident)

    def transmitir_lora(self):
        self._atualizar_botoes()
        if self.botao_transmitir.instate(["disabled"]):
            return
        ident, geracao = self._selecionado(), self.geracao_usb
        if not messagebox.askyesno("Transmitir ensaio por LoRa",
                f"Transmitir o arquivo original do ensaio {ident} pelo rádio da bancada?", parent=self):
            return
        self._atualizar_botoes()
        if (geracao != self.geracao_usb or ident != self._selecionado()
                or self.botao_transmitir.instate(["disabled"])):
            return
        self.pedido_lora = True
        self.texto_lora.set(f"{ident} · aguardando aceitação do ENVIAR.")
        self.visualizacao.select(self.pagina_lora)
        self._atualizar_botoes()
        self.app.comunicacao_usb.solicitar_lora("ENVIAR", self.app.usb_status_real["sessao"], ident)

    def controlar_lora(self, comando):
        botao = self.botao_cancelar_lora if comando == "CANCELAR" else self.botao_consultar_lora
        if botao.instate(["disabled"]):
            return
        ident = self.transferencia["id"]
        geracao = self.geracao_usb
        if comando == "CANCELAR" and not messagebox.askyesno("Cancelar envio local",
                f"Cancelar a transferência {ident} no transmissor?", parent=self):
            return
        if (geracao != self.geracao_usb or not self.transferencia or ident != self.transferencia["id"]
                or botao.instate(["disabled"])):
            return
        self.pedido_lora = True
        self._atualizar_botoes()
        self.app.comunicacao_usb.solicitar_lora(comando, self.app.usb_status_real["sessao"], ident)

    def evento_lora(self, evento):
        if evento["sessao"] != (self.app.usb_status_real or {}).get("sessao"):
            return
        self.pedido_lora = False
        if evento["tipo"] == "lora_aviso":
            texto = evento["texto"]
            self.app.registrar_erro("LoRa / USB", texto, nivel="AVISO")
            if self.transferencia:
                texto += "\nÚltimo retrato: " + texto_transferencia(self.transferencia)
        else:
            self.transferencia = evento["transferencia"]
            texto = (f"Transferência {self.transferencia['id']}\n"
                     + texto_transferencia(self.transferencia)
                     + f"\nEstado do ESP32: {self.transferencia['estado']}")
        self.texto_lora.set(texto)
        self._atualizar_botoes()

    def recuperar(self):
        if self.pedido_lora or (self.transferencia or {}).get("ativa"):
            return
        ident = self._selecionado()
        if ident is None or not self.pronto or self.busy:
            return
        if self.itens.get(ident, {}).get("condicao") not in ("concluido", "incompleto") or self.itens[ident].get("em_uso"):
            self.estado.set("Arquivo preservado; recuperação indisponível para esta condição.")
            return
        self.recuperacao = None
        self._limpar_amostras()
        self._iniciar(f"Recuperando {ident} em blocos de até quatro...")
        self.app.comunicacao_usb.recuperar_ensaio(ident)

    def receber_evento(self, evento):
        tipo = evento["tipo"]
        if tipo == "catalogo_iniciado":
            self.busy = True
        elif tipo == "catalogo_progresso":
            self.estado.set(f"Catálogo: {evento['quantidade']} entradas em {evento['paginas']} página(s)...")
        elif tipo == "catalogo_lista":
            self.itens = {d["ensaio_id"]: d for d in evento["itens"]}
            self.tabela.delete(*self.tabela.get_children())
            self._filtrar_catalogo()
            self.visualizacao.select(self.pagina_catalogo)
            self._id_selecionado = None
            self.detalhe = None
            self.recuperacao = None
            self._limpar_amostras()
            self.metadados.set("Selecione um registro para consultar detalhes (sem apagar dados).")
            self.estado.set(f"Catálogo completo: {len(self.itens)} arquivos. Revisão {evento['revisao']}.")
            self.busy = False
        elif tipo == "catalogo_espaco":
            self.visualizacao.select(self.pagina_informacoes)
            v = evento["espaco"]
            self.espaco.set(f"LittleFS: total {v['total_bytes']} B; usado {v['usado_bytes']} B; "
                            f"livre {v['livre_bytes']} B; reserva {v['reserva_bytes']} B.")
            self.estado.set("ESPACO confirmado pelo ESP32.")
            self.busy = False
        elif tipo == "catalogo_detalhes":
            # A seleção continua acessível durante a consulta assíncrona.
            # Uma resposta antiga não pode aparecer como metadados do novo ensaio.
            if evento["detalhe"].get("ensaio_id") != self._selecionado():
                self.estado.set("Seleção alterada durante a consulta; detalhes antigos ignorados.")
                self._detalhes_obsoletos = True
                return
            self._detalhes_obsoletos = False
            self.detalhe = evento["detalhe"]
            self.visualizacao.select(self.pagina_informacoes)
            d = self.detalhe
            self.metadados.set(f"ID: {d['ensaio_id']} | Condição: {d['condicao']} | "
                                f"Slots: {d['amostras_disponiveis']} | Rodapé: "
                                f"{'sim' if d['fechamento_confirmado'] else 'não'} | "
                                f"Data: {d.get('data') or '?'} | Coeficiente gravado: {d.get('coeficiente', '?')} contagens/kgf | "
                                f"Observações: {d.get('observacoes', '')} | Motivo: {d.get('motivo', '')}")
            if not self.busy:
                return
            # Para recuperação, manter ocupado até finalizar os blocos.
            if d["ensaio_id"] == self._selecionado():
                self.estado.set("Metadados recebidos; preparando leitura, se solicitada...")
        elif tipo == "catalogo_detalhes_fim":
            self.detalhes_finalizados()
        elif tipo == "recuperacao_progresso":
            if evento["ensaio_id"] == self._selecionado():
                self.estado.set(f"Recuperação: {evento['recebidas']}/{evento['total']} slots; "
                                f"{evento['invalidas']} inválido(s) reportado(s).")
        elif tipo == "recuperacao_concluida":
            if evento["recuperacao"].id != self._selecionado():
                # O usuário pode selecionar outro ensaio enquanto os blocos chegam.
                # Nunca liberar exportação de A quando a tela aponta para B.
                self.recuperacao = None
                self._limpar_amostras()
                self.busy = False
                self.estado.set("Seleção alterada durante a recuperação; resultado antigo descartado. "
                                "Selecione e recupere novamente o ensaio desejado.")
                self._atualizar_botoes()
                return
            self.recuperacao = evento["recuperacao"]
            self._mostrar_registros()
            self.visualizacao.select(self.pagina_amostras)
            self.estado.set(f"Recuperação completa: {len(self.recuperacao.registros)} slots; "
                            f"CRC inválido: {self.recuperacao.invalidos}. "
                            "Dados originais preservados no ESP32.")
            self.busy = False
        elif tipo == "catalogo_falha":
            self.busy = False
            self.recuperacao = None
            self.estado.set(f"FALHA / parcial descartado: {evento['motivo']}")
            self.app.registrar_erro("USB04 / LittleFS", evento["motivo"], nivel="AVISO")
        self._atualizar_botoes()

    def detalhes_finalizados(self):
        self.busy = False
        if getattr(self, "_detalhes_obsoletos", False):
            self.estado.set("Seleção alterada durante a consulta; selecione e consulte novamente.")
            self._detalhes_obsoletos = False
        else:
            self.estado.set("Detalhes consultados; nenhum dado foi modificado.")
        self._atualizar_botoes()

    def _mostrar_registros(self):
        self._limpar_amostras()
        if not self.recuperacao:
            return
        # Protege a responsividade da GUI em arquivos grandes; exportações incluem TODOS os slots.
        registros = self.recuperacao.registros
        mostrar = registros if len(registros) <= 600 else registros[:300] + registros[-300:]
        for r in mostrar:
            self.amostras.insert("", "end", values=(r["indice"], "OK" if r["valida"] else "ERRO",
                                      r.get("tempo_ms", ""), r.get("empuxo_kgf", ""), r.get("codigo", "")))
        self.resumo_amostras.set(f"Exibindo {len(mostrar)} de {len(registros)} amostras de {self.recuperacao.id}"
                                  + (" (prévia; exportações incluem todas)" if len(registros) > 600 else ""))
        if len(registros) > 600:
            self.estado.set("Prévia limitada a 600 linhas; CSV/JSON/XLSX contêm todos os slots.")

    def salvar(self, formato):
        if self.recuperacao is None or not self.recuperacao.concluida or self.busy or self._exportando:
            return
        destino = filedialog.asksaveasfilename(parent=self.app, defaultextension="." + formato,
            initialfile=f"ensaio_{self.recuperacao.id}.{formato}",
            filetypes=[(formato.upper(), "*." + formato)])
        if not destino:
            return
        if formato == "xlsx":
            # Excel pode consumir tempo significativo. O worker não acessa Tk nem Serial.
            self._exportando = True
            self.estado.set("Gerando Excel no computador, sem alterar o ESP32...")
            self._atualizar_botoes()
            recuperacao = self.recuperacao  # Referência local da recuperação já concluída.
            Thread(target=self._salvar_excel_worker, args=(recuperacao, destino),
                   name="usb05-exportar-xlsx", daemon=True).start()
            self.after(50, self._conferir_exportacao_excel)
            return
        try:
            if formato == "csv":
                exportar_csv(self.recuperacao, destino)
            elif formato == "json":
                exportar_json(self.recuperacao, destino)
            else:
                raise ValueError("Formato não reconhecido")
            self.estado.set(f"{formato.upper()} salvo no computador; LittleFS não modificado.")
        except (OSError, ValueError) as erro:
            messagebox.showerror("Falha ao salvar", str(erro), parent=self.app)
            self.app.registrar_erro("Exportação USB04", str(erro))

    def _salvar_excel_worker(self, recuperacao, destino):
        try:
            exportar_xlsx(recuperacao, destino)
            self._retorno_exportacao.put((True, ""))
        except Exception as erro:
            # Resposta volta à thread Tk via fila; nunca acessar widgets aqui.
            self._retorno_exportacao.put((False, str(erro)))

    def _conferir_exportacao_excel(self):
        try:
            sucesso, motivo = self._retorno_exportacao.get_nowait()
        except Empty:
            if self.winfo_exists():
                self.after(50, self._conferir_exportacao_excel)
            return
        self._exportando = False
        self._atualizar_botoes()
        if sucesso:
            self.estado.set("XLSX salvo no computador; LittleFS não modificado. Leituras não calibradas.")
        else:
            self.estado.set("Falha ao salvar XLSX; dados originais preservados.")
            self.app.registrar_erro("Exportação USB05 / Excel", motivo)
            messagebox.showerror("Falha ao salvar Excel", motivo, parent=self.app)
