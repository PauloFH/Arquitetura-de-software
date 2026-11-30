# Correções — Entrega 2

Base: cópia de `../projeto/Estacionamentosystem.sysadl` (entrega 1).
Feedback: requisitos bons; IBD com decisões fracas, sem módulos/hierarquia; relatório bom; forte referência ao Midway.

## 0. Modelo × relatório (inconsistências)
O relatório (seção 4) descreve portas e elementos que NÃO existem no `.sysadl`:
- [ ] Portas `pLidaEntrada`, `plcLeitura`, `trigEntrada`, `tktGerado`, `notificaEnt`, `detVaga`, `qrLido`, `plcManual`, `reqPgto`, `calcTarifa`, `execPgto`, `vldPagamento`, `envioRecibo`, `impComprovante`, `chkTicket`, `chkPagamento`, `outAbrirSai`, `abrSaida` (modelo usa outros nomes)
- [ ] Componente `Database`, gerenciador de emergência, LED de disponibilidade, interface administrativa (citados, não modelados)
- [ ] Portas `DeteccaoVeiculoIPT/OPT` (citadas na 3.2, não existem)
- [ ] Fluxo de entrada: relatório diz câmera → sistemaTicket; modelo liga câmera → cancela
- [ ] Decidir: alinhar o modelo ao relatório ou o relatório ao modelo (regerar tabela 4.4)

## 1. IBD — hierarquia e módulos
- [ ] Juntar defs duplicadas: `CameraPlacaCP`, `CancelaCP` (2 instâncias cada)
- [ ] Cancela só recebe `Comando` (tirar placa e InformacoesEntrada/Saida)
- [ ] Criar `ControladorAcessoCP` (monta InformacoesEntrada/Saida a partir da placa)
- [ ] Marcar dispositivos como `boundary` (câmera, cancela, sensores, totem, display)
- [ ] Compostos: `SubsistemaEntrada`, `SubsistemaSaida`, `SubsistemaPagamento`, `SubsistemaVagas`, `NucleoGestao`
- [ ] Portas de fronteira no `SistemaDeEstacionamento` + `delegations`
- [ ] Nomes de porta únicos na configuração (acabar com bindings ambíguos `placaLida = placa` repetido)
- [ ] Enum `Comando { Abrir, Fechar }`

## 2. Fluxos incompletos
- [ ] Ligar `SistemaTicketCP.ticketGerado`
- [ ] Ligar `InterfaceUsuarioCP.comando`
- [ ] `horarioEntrada` do pagamento vir do sistemaTicket, não do totem
- [ ] `ConfiguracaoEstacionamento` com porta/componente (req 1.1.x)
- [ ] Revalidar tolerância na saída (req 1.3.8 / 1.3.9)
- [ ] Sensor de passagem na cancela (req 1.2.5)
- [ ] Entrada de emergência (req 1.2.4)
- [ ] Sensores de vaga com multiplicidade

## 3. Requisitos
- [ ] Adicionar `satisfy` requisito → componente
- [ ] Preencher tabela de alocação
- [x] Numeração: falta 1.3.4 (agora FormasPagamentoFR)
- [ ] Revisar direção do `derive` (ExibirVagasFR / AtualizarVagasFR)
- [x] NFRs mensuráveis (2.1, 2.3, 2.4)
- [ ] Req. do tipo de operação (1.1.2) refletido em tipo
- [x] Avaliar: perda de ticket, falha de leitura de placa, mensalistas, evasão (1.2.6–1.2.9, 1.3.10, 1.3.11)
- [x] Definir como o mensalista é identificado na saída (cartão ou placa?)
- [x] Estrutura: trocar QR Code → código de barras (`datatype QRCode`, `QRCodeIPT/OPT`, `QRCodeCN`, `qrLeitura`, `qrCodeLido`, `QRCodeTotem`)
- [ ] Estrutura: novos dispositivos boundary — `BotaoTicketCP`, `LeitorCartaoCP` (mensalista), `LeitorCodigoBarrasCP` (saída), `InterfoneCP`

## 4. Relatório
- [ ] Citar Midway como estudo de caso + tabela "Midway × decisão do modelo × justificativa"
- [ ] Seção de decisões arquiteturais (contexto → decisão → alternativa)
- [ ] Matriz de rastreabilidade requisito × componente
- [ ] Um IBD por subsistema + visão geral
- [ ] Unificar texto repetido na 3.1 (dois parágrafos dizem a mesma coisa)
