// GERADO por gerar-equacoes.py a partir de ../entrega-final/. Nao editar a mao.
window.MODELO = {
 "contagens": {
  "reqTotal": 31,
  "reqFR": 23,
  "reqNFR": 8,
  "reqSatisfied": 30,
  "reqComRestricao": 19,
  "pacotes": 6,
  "modulos": 5,
  "controladores": 6,
  "boundary": 9,
  "atividades": 6,
  "acoes": 15,
  "restricoes": 19,
  "executaveis": 15,
  "cenarios": 8,
  "cEntrada": 6,
  "cSaida": 6,
  "cPagamento": 4,
  "cSensorVaga": 100,
  "cPainelVagas": 6
 },
 "equacoes": {
  "VerificarLiberacaoEntradaEQ": "cmd == ( ( passagem == DeteccaoVeiculo::Presenca && ocupacaoVg->lotado == false ) ? ComandoCancela::Abrir : ComandoCancela::Fechar )",
  "CancelaAbertaEQ": "cmd == ComandoCancela::Abrir",
  "RegistrarEntradaEQ": "entradaReg->placa == placa && entradaReg->cancelaId == idCancela",
  "GerarTicketEQ": "ticket->placa == entradaReg->placa && ticket->horarioEntrada == entradaReg->horario",
  "IdentificarSessaoEQ": "consultaTotem == identificacao",
  "SessaoEncontradaEQ": "sessaoSE->encontrada == true",
  "CalcularTarifaEQ": "tarifa->ticketId == sessao->ticket->id && tarifa->tempoPermanencia == sessao->tempoPermanencia && tarifa->valorDevido == sessao->tempoPermanencia * config->tarifaPorHora - sessao->valorPago",
  "PagamentoSuficienteEQ": "pagamentoPS->ticketId == tarifaPS->ticketId && pagamentoPS->valor >= tarifaPS->valorDevido",
  "RegistrarPagamentoEQ": "registro->ticketId == pagamentoEf->ticketId && registro->valorPago == pagamentoEf->valor && registro->tolerancia == config->toleranciaPagamento && registro->status == StatusPagamento::PagoDentroTolerancia",
  "EmitirComprovanteEQ": "comprovante->ticketId == registro->ticketId && comprovante->valorPago == registro->valorPago && comprovante->placa == sessao->ticket->placa && comprovante->horarioEntrada == sessao->ticket->horarioEntrada",
  "ConsultarSessaoPorPlacaEQ": "consulta->placa == placa",
  "VerificarLiberacaoSaidaEQ": "cmd == ( ( emergencia == ComandoEmergencia::Ativar || ( passagem == DeteccaoVeiculo::Presenca && sessao->encontrada == true && sessao->statusPagamento == StatusPagamento::PagoDentroTolerancia ) ) ? ComandoCancela::Abrir : ComandoCancela::Fechar )",
  "RegistrarSaidaEQ": "saidaReg->placa == placa && saidaReg->cancelaId == idCancelaRS && ( sessaoRS->encontrada == false || saidaReg->ticketId == sessaoRS->ticket->id )",
  "AtualizarOcupacaoEQ": "controle->vagasOcupadas + controle->vagasLivres == size(vagas) && controle->vagasLivres >= 0 && controle->lotado == ( controle->vagasLivres == 0 )",
  "ConfiguracaoValidaEQ": "configCV->capacidade > 0 && configCV->tarifaPorHora >= 0",
  "ValidarConfiguracaoEQ": "validada == config",
  "ContabilizarEntradaEQ": "fluxoCE->entradasDia >= 1 && fluxoCE->saidasDia >= 0",
  "ContabilizarSaidaEQ": "fluxoCS->saidasDia >= 1 && fluxoCS->entradasDia == anteriorCS->entradasDia",
  "GerarEstatisticasEQ": "estatisticas->vagasLivres == ocupacaoEst->vagasLivres && estatisticas->entradasDia == fluxoEst->entradasDia && estatisticas->saidasDia == fluxoEst->saidasDia && estatisticas->taxaOcupacao == ocupacaoEst->vagasOcupadas / ( ocupacaoEst->vagasOcupadas + ocupacaoEst->vagasLivres )"
 },
 "alocacoes": [
  {
   "atividade": "EntradaAC",
   "controlador": "ControladorEntradaCP",
   "modulo": "ModuloEntradaCP"
  },
  {
   "atividade": "PagamentoAC",
   "controlador": "ControladorPagamentoCP",
   "modulo": "ModuloPagamentoCP"
  },
  {
   "atividade": "SaidaAC",
   "controlador": "ControladorSaidaCP",
   "modulo": "ModuloSaidaCP"
  },
  {
   "atividade": "VagasAC",
   "controlador": "GerenciadorVagasCP",
   "modulo": "ModuloVagasCP"
  },
  {
   "atividade": "AdministracaoAC",
   "controlador": "ControladorAdministracaoCP",
   "modulo": "ModuloAdministracaoCP"
  },
  {
   "atividade": "MonitorOperacaoAC",
   "controlador": "MonitorOperacaoCP",
   "modulo": "ModuloAdministracaoCP"
  }
 ],
 "cenarios": [
  {
   "id": "C1",
   "nome": "Jornada completa QR pago",
   "entrada": "Abrir",
   "saida": "Abrir"
  },
  {
   "id": "C2",
   "nome": "Estacionamento lotado bloqueia entrada",
   "entrada": "Fechar",
   "saida": "Abrir"
  },
  {
   "id": "C3",
   "nome": "Pagamento pela placa no totem",
   "entrada": "Abrir",
   "saida": "Abrir"
  },
  {
   "id": "C4",
   "nome": "Tolerancia expirada bloqueia saida e cobra excedente",
   "entrada": "Abrir",
   "saida": "Fechar"
  },
  {
   "id": "C5",
   "nome": "Emergencia libera saida sem pagamento",
   "entrada": "Abrir",
   "saida": "Abrir"
  },
  {
   "id": "C6",
   "nome": "Saida sem pagamento bloqueada",
   "entrada": "Abrir",
   "saida": "Fechar"
  },
  {
   "id": "C7",
   "nome": "Pico de movimento - 6 cancelas",
   "entrada": "Abrir",
   "saida": "Abrir"
  },
  {
   "id": "C8",
   "nome": "Lotado no pico - 6 cancelas",
   "entrada": "Fechar",
   "saida": "Abrir"
  }
 ],
 "derivacoes": {
  "CobrarExcedenteToleranciaFR": [
   "LiberarSaidaFR"
  ],
  "ExibirVagasFR": [
   "AtualizarVagasFR"
  ]
 }
};
