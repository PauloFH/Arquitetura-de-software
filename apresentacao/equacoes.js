// GERADO por gerar-equacoes.py a partir de ../EstacionamentoSystem.sysadl. Nao editar a mao.
window.MODELO = {
 "contagens": {
  "reqTotal": 31,
  "reqFR": 23,
  "reqNFR": 8,
  "reqSatisfied": 30,
  "pacotes": 6,
  "modulos": 5,
  "controladores": 5,
  "boundary": 10,
  "atividades": 5,
  "acoes": 13,
  "restricoes": 16
 },
 "equacoes": {
  "VerificarLiberacaoEntradaEQ": "passagem == DeteccaoVeiculo::Presenca && vagas->lotado == false ? cmd == ComandoCancela::Abrir : cmd == ComandoCancela::Fechar",
  "CancelaAbertaEQ": "cmd == ComandoCancela::Abrir",
  "RegistrarEntradaEQ": "entrada->placa == placa",
  "GerarTicketEQ": "ticket->placa == entrada->placa && ticket->horarioEntrada == entrada->horario",
  "MontarConsultaSessaoEQ": "consulta->qrCode == qr && consulta->placa == placa",
  "SessaoEncontradaEQ": "sessaoSE->encontrada == true",
  "CalcularTarifaEQ": "tarifa->valorDevido == tarifa->tempoPermanencia * config->tarifaPorHora - sessao->valorPago",
  "RegistrarPagamentoEQ": "registro->ticketId == pagamento->ticketId && registro->valorPago == pagamento->valor && registro->limiteSaida == registro->horarioPagamento + config->toleranciaPagamento && registro->status == StatusPagamento::PagoDentroTolerancia",
  "EmitirComprovanteEQ": "comprovante->ticketId == registro->ticketId && comprovante->valorPago == registro->valorPago && comprovante->horarioPagamento == registro->horarioPagamento && comprovante->limiteSaida == registro->limiteSaida",
  "ConsultarSessaoPorPlacaEQ": "consulta->placa == placa",
  "VerificarLiberacaoSaidaEQ": "emergencia == ComandoEmergencia::Ativar || ( passagem == DeteccaoVeiculo::Presenca && sessao->encontrada == true && sessao->statusPagamento == StatusPagamento::PagoDentroTolerancia ) ? cmd == ComandoCancela::Abrir : cmd == ComandoCancela::Fechar",
  "RegistrarSaidaEQ": "saida->placa == placa && ( emergenciaRS == ComandoEmergencia::Ativar || saida->horario <= sessaoRS->limiteSaida )",
  "AtualizarOcupacaoEQ": "controle->vagasLivres >= 0 && controle->lotado == ( controle->vagasLivres == 0 ) && controle->vagasOcupadas + controle->vagasLivres == anterior->vagasOcupadas + anterior->vagasLivres",
  "ConfiguracaoValidaEQ": "configCV->capacidade > 0 && configCV->tarifaPorHora >= 0",
  "ValidarConfiguracaoEQ": "validada == config",
  "GerarEstatisticasEQ": "estatisticas->vagasLivres == ocupacao->vagasLivres && estatisticas->entradasDia == ocupacao->entradasDia && estatisticas->saidasDia == ocupacao->saidasDia && estatisticas->taxaOcupacao == ocupacao->vagasOcupadas / ( ocupacao->vagasOcupadas + ocupacao->vagasLivres )"
 }
};
