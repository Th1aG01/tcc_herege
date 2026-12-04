# CAL 01B EXP2 — Relatório preliminar da etapa de leitura autorizada

**Projeto:** TCC Bancada de Empuxo BRAVO/UNIVAP  
**Data de preparação:** 17/11/2026 (horário do operador)  
**Firmware oficial:** V0.17.1 R1 (preservado)  
**Firmware candidato:** V0.17.2-CAL01B-EXP2 (não gravado)  
**Decisão da Coordenação:** apenas leitura não destrutiva, inventário e backup. Sem ensaio, upload ou rollback.

## Evidências existentes

- Compilação-alvo da EXP2 evidenciada pelo `resultado(3).txt`: DOIT ESP32 DEVKIT V1, core 3.3.12, `esptool` 5.3.1, 397.176 bytes de programa e 63.252 bytes de variáveis globais. O log contém reutilização de objetos de cache; compilação limpa independente ainda não foi executada nesta etapa.
- Checkpoint 16 reporta 174/174 cenários C++ e 15/15 verificações estáticas. Os cenários não foram reexecutados nesta etapa de leitura.
- `default.csv` candidato possui partição `spiffs`/LittleFS em `0x290000`, `0x160000` bytes, para chip de 4 MB. A tabela realmente instalada na R1 ainda não foi lida.

## Procedimento preparado

1. Confirmar ignição desconectada, placa ociosa, porta COM livre.
2. Ler `flash-id` e `read-flash 0x8000 0x1000`.
3. Comparar tabela com `default.csv`, incluindo campos, offsets, tamanho, flags e checksum MD5 quando presente.
4. **Somente se houver correspondência**, ler `read-flash 0x0 0x400000`.
5. Confirmar layout no dump integral e ler `read-flash 0x290000 0x160000` de forma independente.
6. Comparar bytes e SHA-256 da partição LittleFS, guardar cópias privadas e redundantes.
7. Inventariar a R1 pelos comandos USB de consulta (`IDENTIFICAR`, `STATUS`, `ESPACO`, `LISTAR_ENSAIOS`, `CONSULTAR_ENSAIO`, `LER_AMOSTRAS`), incluindo arquivos incompletos e CRCs.

## Testes de software executados nesta preparação

- `python -m py_compile`: aprovado para o verificador offline.
- Cinco cenários sintéticos do verificador: tabela correspondente, backup íntegro com 2 leituras, backup divergente, checksum MD5 inválido e layout divergente — **5/5 resultados esperados obtidos**.
- Scripts PowerShell: verificados por inspeção, **não executados em Windows** e **não testados com ESP32 físico**.

## Evidências a preencher após execução pelo operador

| Item | Estado atual |
|---|---|
| Ignição fisicamente isolada comprovada | PENDENTE |
| Firmware R1 identificado na USB | PENDENTE |
| Tamanho real da Flash | PENDENTE |
| SHA-256 do setor 0x8000 | PENDENTE |
| MD5 e layout da tabela real | PENDENTE |
| Backup integral de 4.194.304 bytes | PENDENTE |
| Segunda leitura isolada LittleFS | PENDENTE |
| Correspondência byte a byte | PENDENTE |
| Cópia redundante privada | PENDENTE |
| Catálogo de ensaios completos/incompletos | PENDENTE |
| Leitura lógica e CRCs dos ensaios | PENDENTE |
| Teste de restauração em dispositivo reserva | FORA DO ESCOPO; NÃO EXECUTADO |

## Riscos e recomendação

- Um backup de bytes não prova por si só a recuperabilidade lógica de todos os registros nem a restaurabilidade física.
- O esptool reinicia o microcontrolador ao conectar/sair; não executar durante aquisição.
- Qualquer incompatibilidade entre a tabela gravada e o CSV é condição de interrupção obrigatória.
- As capturas contêm potencialmente informações privadas (dados NVS, identificadores e ensaios); **não publicar ou anexar dumps `.bin`**. Compartilhar somente relatório redigido/anonimizado.
- **Parecer atual:** procedimento de leitura está preparado; gravação EXP2 **não recomendada** até comprovação dos backups e decisão separada da Coordenação.

**Limite factual:** nenhuma leitura física nem backup real foram executados neste ambiente.
