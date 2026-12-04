"""USB 04/05 — painel REAL de leitura LittleFS, separado da memória demonstrativa."""
import tkinter as tk
from queue import Empty, Queue
from threading import Thread
from tkinter import ttk, filedialog, messagebox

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
        self._id_selecionado = None
        self.estado = tk.StringVar(self, value="Conecte o ESP32 e consulte a memória. Somente leitura.")
        self.espaco = tk.StringVar(self, value="LittleFS: espaço ainda não consultado")
        self.metadados = tk.StringVar(self, value="Selecione um ensaio para consultar os metadados.")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=2)
        self.rowconfigure(6, weight=1)
        ttk.Label(self, text="Memória real do ESP32 · LittleFS", style="Secao.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Label(self, text="Consulta e recuperação não destrutivas; nenhum registro é apagado.",
                  style="Discreto.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 8))
        acoes = ttk.Frame(self, style="Painel.TFrame")
        acoes.grid(row=2, column=0, sticky="ew", pady=(0, 8))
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

        lista = ttk.Frame(self, style="Painel.TFrame")
        lista.grid(row=3, column=0, sticky="nsew")
        lista.columnconfigure(0, weight=1)
        lista.rowconfigure(0, weight=1)
        self.tabela = ttk.Treeview(lista, columns=("condicao", "formato", "qtd", "nome"),
                                  show="tree headings", selectmode="browse", style="Memoria.Treeview", height=5)
        self.tabela.heading("#0", text="ID no ESP32")
        self.tabela.column("#0", width=220, stretch=True)
        for coluna, label, largura in (("condicao", "Condição", 125), ("formato", "Formato", 65),
                                       ("qtd", "Slots", 65), ("nome", "Nome declarado", 200)):
            self.tabela.heading(coluna, text=label)
            self.tabela.column(coluna, width=largura, minwidth=50, stretch=coluna == "nome")
        self.tabela.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(lista, orient="vertical", command=self.tabela.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tabela.configure(yscrollcommand=sb.set)
        self.tabela.bind("<<TreeviewSelect>>", self._selecionar)
        ttk.Label(self, textvariable=self.espaco, style="Discreto.TLabel").grid(
            row=4, column=0, sticky="w", pady=(8, 2))
        info = ttk.Label(self, textvariable=self.metadados, style="Discreto.TLabel",
                         wraplength=1000, justify="left")
        info.grid(row=5, column=0, sticky="ew", pady=(0, 6))
        sub = ttk.Frame(self, style="Painel.TFrame")
        sub.grid(row=6, column=0, sticky="nsew")
        sub.columnconfigure(0, weight=1)
        sub.rowconfigure(0, weight=1)
        self.amostras = ttk.Treeview(sub, columns=("indice", "validade", "tempo", "valor", "falha"),
                                    show="headings", style="Memoria.Treeview", height=4)
        for col, lbl, w in (("indice", "Índice", 75), ("validade", "CRC", 65),
                            ("tempo", "Tempo ESP32 (ms)", 130), ("valor", "Leitura (não calibrada)*", 180),
                            ("falha", "Diagnóstico", 230)):
            self.amostras.heading(col, text=lbl)
            self.amostras.column(col, width=w, minwidth=60, stretch=col == "falha")
        self.amostras.grid(row=0, column=0, sticky="nsew")
        sb2 = ttk.Scrollbar(sub, orient="vertical", command=self.amostras.yview)
        sb2.grid(row=0, column=1, sticky="ns")
        self.amostras.configure(yscrollcommand=sb2.set)
        baixo = ttk.Frame(self, style="Painel.TFrame")
        baixo.grid(row=7, column=0, sticky="ew", pady=(8, 2))
        for coluna in range(3):
            baixo.columnconfigure(coluna, weight=1)
        ttk.Label(baixo, textvariable=self.estado, style="Discreto.TLabel",
                  justify="left", wraplength=780).grid(row=0, column=0, columnspan=3, sticky="ew")
        self.botao_csv = ttk.Button(baixo, text="Salvar CSV", command=lambda: self.salvar("csv"))
        self.botao_csv.grid(row=1, column=0, sticky="ew", padx=4, pady=(6, 0))
        self.botao_json = ttk.Button(baixo, text="Salvar JSON", command=lambda: self.salvar("json"))
        self.botao_json.grid(row=1, column=1, sticky="ew", padx=4, pady=(6, 0))
        self.botao_xlsx = ttk.Button(baixo, text="Salvar Excel", command=lambda: self.salvar("xlsx"))
        self.botao_xlsx.grid(row=1, column=2, sticky="ew", padx=4, pady=(6, 0))
        ttk.Label(self, text="* A interface não comprova calibração metrológica. O coeficiente gravado está nos metadados.",
                  style="Discreto.TLabel").grid(row=8, column=0, sticky="w")
        self._atualizar_botoes()

    def invalidar_sessao(self):
        """Não reutiliza catálogo remoto depois de reboot/queda de USB.

        Uma recuperação JÁ concluída permanece exportável como cópia local;
        parcial é descartada sem transformar lacunas em medições.
        """
        self.pronto = False
        self.busy = False
        self.itens.clear()
        self.tabela.delete(*self.tabela.get_children())
        self._id_selecionado = None
        self.detalhe = None
        if self.recuperacao is None or not self.recuperacao.concluida:
            self.recuperacao = None
            self._limpar_amostras()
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
        recuperavel = (item is not None and item.get("condicao") in ("concluido", "incompleto")
                       and item.get("em_uso") is False)
        self.botao_recuperar.state(["!disabled"] if livre and recuperavel else ["disabled"])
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

    def recuperar(self):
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
            for ident, it in self.itens.items():
                self.tabela.insert("", "end", iid=ident, text=ident,
                                   values=(it["condicao"], it["formato"],
                                           it["amostras_disponiveis"], it["nome"]))
            self._id_selecionado = None
            self.detalhe = None
            self.recuperacao = None
            self._limpar_amostras()
            self.metadados.set("Selecione um registro para consultar detalhes (sem apagar dados).")
            self.estado.set(f"Catálogo completo: {len(self.itens)} arquivos. Revisão {evento['revisao']}.")
            self.busy = False
        elif tipo == "catalogo_espaco":
            v = evento["espaco"]
            self.espaco.set(f"LittleFS: total {v['total_bytes']} B; usado {v['usado_bytes']} B; "
                            f"livre {v['livre_bytes']} B; reserva {v['reserva_bytes']} B.")
            self.estado.set("ESPACO confirmado pelo ESP32.")
            self.busy = False
        elif tipo == "catalogo_detalhes":
            self.detalhe = evento["detalhe"]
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
            self.estado.set(f"Recuperação: {evento['recebidas']}/{evento['total']} slots; "
                            f"{evento['invalidas']} inválido(s) reportado(s).")
        elif tipo == "recuperacao_concluida":
            self.recuperacao = evento["recuperacao"]
            self._mostrar_registros()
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
