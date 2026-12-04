# CHECKPOINT 05 — Firmware ESP32 V0.18 recebida, análise inicial

**Data:** 16/11/2026  
**Projeto:** Bancada de Empuxo BRAVO / UNIVAP  
**Situação:** V0.18 IMPLEMENTADA e com evidências de validação nativa; build ESP32 e validação física pendentes.

## 1. Fonte e integridade

- Arquivo recebido: `Bancada_Empuxo_V0_18_Flash_Externa(1).zip`.
- SHA-256 do ZIP recebido: `754167ded70a97c973efb430c7e0684f0bcdf3be360fbdb41703a47014e6647e`.
- SHA-256 da V0.17 anterior: `8e3f904c3f3a25881d212b8fa7d5f427617c3544565aab7e0bd9b561b71b5f57`, conferido novamente.
- Pacote V0.18 contém código-fonte, drivers `FlashNor.h`, `BackendExterno.h`, `ConfiguracaoFlash.h`, `RadioPolling.h`, LittleFS 2.11.3, utilitários de diagnóstico/preparação, testes, registros, documentação e diff.
- A versão anterior e o ZIP recebido permanecem intactos; as verificações locais utilizaram uma cópia extraída.

## 2. Decisões e alterações

- Backend: memória Flash SPI externa EF4015 / 16 Mbits (2 MiB), em GPIO 13 (CS). Não há fallback para LittleFS interno.
- SPI compartilhado: SCK 18, MISO 19, MOSI 23; LoRa CS 21, RST 14, DIO0 26; demais pinos e configurações preservados conforme documentação da entrega.
- Firmware principal NÃO formata automaticamente; a entrega inicial mantém `FLASH_PERMITIR_ESCRITA=0`, com início e exclusão de ensaios bloqueados até liberação deliberada.
- Utilitário `PrepararFlashVazia` tem autorização serial específica e só permite provisionamento se o chip inteiro estiver em FF. Não executá-lo com dados não avaliados.
- Estruturas de gravação formato 3, USB JSON protocolo 2 e transporte LoRa BT/1 documentados como preservados.
- O tratamento de conclusão TX LoRa mudou para polling, evitando SPI concorrente em ISR, ainda dependente de validação física.

## 3. Evidências e testes

**Relatório do Work incluído na entrega:** 141/141 regressões + 76/76 adicionais aprovadas em ambiente nativo/simulado. A auditoria relata bloqueio da compilação para ESP32 por ausência de plataforma do core no ambiente do Work. Essas contagens são evidências fornecidas, não testes físicos.

**Verificações adicionais nesta coordenação:** inspeção do ZIP, conferência dos hashes, leitura de código e documentação e reexecução pontual de 10 casos dos binários nativos incluídos, todos com exit code zero: `identidade`, `aq_inicio_real`, `lr_formato_integridade`, `jedec_ausente`, `jedec_incorreto`, `boot_vazio`, `driver_limites`, `persistencia_gravar`, `persistencia_ler`, `lora_spi`. Os últimos dois de persistência foram executados em sequência com a mesma imagem de NOR simulada. A tentativa de reexecução da suíte inteira ultrapassou o tempo disponível, não sendo declarada aprovada nesta execução independente.

**Não executado/pendente:** compilação cruzada para ESP32, upload, inicialização V0.18 na protoboard, escrita física, reboot/recuperação, ensaio com carga, latência de aquisição, integridade físico-LoRa, integridade após queda de energia.

## 4. Riscos e precauções

1. Validar configuração Arduino-ESP32/core/bibliotecas/partição e compilar o sketch real **antes de alterar o bloqueio de escrita**.
2. Manter a ignição fisicamente desabilitada. A V0.18 não autoriza operação de motor.
3. Preservar conteúdos internos anteriores; não selecionar apagar Flash completa, não alterar partições sem motivo.
4. O JEDEC EF 40 15 foi previamente medido no hardware, mas isso não valida persistência física.
5. O filesystem LittleFS externo ainda não foi preparado/comprovado fisicamente. Uma tentativa de `mount` em chip vazio pode falhar e isso é esperado, não justifica formatação automática.
6. Erases e commits síncronos do NOR podem aumentar intervalos entre amostras HX711; a taxa deve ser caracterizada.

## 5. Próxima etapa — Chat + testes físicos

1. Abrir `Bancada_Empuxo_V0_18/Bancada_Empuxo_V0_18.ino` no Arduino IDE 2.
2. Usar ArduinoJson 7.4.2, LoRa 0.8.0, HX711 0.7.5; registrar versão do core ESP32 e configuração de partição. Não assumir que a compilação do Work substitui isso.
3. Conferir `ConfiguracaoFlash.h`: `#define FLASH_PERMITIR_ESCRITA 0`.
4. **Somente compilar** e compartilhar log de erro se houver. Evitar alterações aleatórias em pinos ou bibliotecas.
5. Se compilar, fazer upload com circuito de ignição desconectado e sem erase total da Flash interna; coletar Monitor Serial a 115200 e a resposta a `IDENTIFICAR`, `STATUS` e `ESPACO`.
6. Decidir preparação física apenas após verificar estado do chip e ausência de dados importantes; em etapa posterior habilitar escrita e testar dois ensaios de poucos segundos + reboot.
7. Após aprovação do ciclo básico de Flash externa, iniciar integração USB da interface Python, mantendo o firmware estável.

**Estado final deste checkpoint:** V0.18 recebida e analisada inicialmente; VALIDADA EM SOFTWARE NATIVO conforme Work e verificação pontual adicional; **NÃO VALIDADA FISICAMENTE**.
