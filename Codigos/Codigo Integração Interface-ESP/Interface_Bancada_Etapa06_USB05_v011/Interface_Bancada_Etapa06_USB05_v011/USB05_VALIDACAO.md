# Validação USB 05 — roteiro de conferência no computador

**Calibração física:** pendente. **Não utilizar ignição ou motor.** A exportação XLSX independe de novas medições físicas.

1. `py -3 -m pip install -r requirements-usb05.txt` e `INICIAR.bat`.
2. Conectar o ESP32 via USB (somente para ler ensaios), abrir **Memória de testes > ESP32 · LittleFS real** e recuperar integralmente o ensaio já existente `778D1746CF2931CC-1`, caso continue disponível.
3. Confirmar a indicação **recuperação completa** antes de exportar; não usar amostras do gráfico ao vivo para essa comparação.
4. Salvar CSV, JSON e Excel do *mesmo* registro. Não apagar nem formatar arquivos do ESP32.
5. No Excel, conferir as três abas, aviso **LEITURA NÃO CALIBRADA**, coeficiente original, condição de fechamento, 297 registros (caso seja o ensaio referenciado), índices 1–297 e tempos originais. Verificar o gráfico XY editável e o eixo X em milissegundos.
6. Comparar cada linha Excel com CSV/JSON usando os campos `indice`, `valida`, `tempo_ms`, `empuxo_kgf`, `codigo`, `origem`, `descricao`. Não ocultar ou reconstruir inválidos. Conferir a ordenação e o total.
7. Experimentar exportação repetida e cancelamento do diálogo, observando se o Tk continua respondendo. Testar desconexão somente se seguro, sem interferir na aquisição existente.
8. Registrar no relatório físico os caminhos dos três arquivos, SHA-256, versão da interface, data, identificação do ESP32, resultado e capturas. **Não interpretar valores como força calibrada.**

A execução deste roteiro com hardware **não** faz parte dos testes automatizados entregues na USB 05.
