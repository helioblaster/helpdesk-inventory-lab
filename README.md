# Help Desk Inventory Lab

Projeto de estudo de suporte técnico N1, com base inicial preparada pelo Dot (IA) para prática posterior. Não representa experiência profissional ou implementação concluída pelo estudante. Todos os dados são fictícios; não acessa dispositivos, rede, contas ou serviços reais.

## Problema

Um inventário desatualizado cria chamados duplicados, associa incidentes a máquinas erradas e atrasa escalonamento. Este laboratório valida um inventário CSV de ativos e uma fila de incidentes, relaciona cada incidente à máquina e recomenda prioridade, responsável e próximo passo de diagnóstico. Não executa alterações de configuração.

## Executar (Python 3.10+; sem dependências externas)

```sh
python inventory.py
python inventory.py --output report.json
python -m unittest discover -s tests -v
```

## Contratos e critérios

- Ativos: identificador e hostname únicos sem distinção de maiúsculas; estado ativo, manutenção ou desativado.
- Incidentes: identificador único, ativo, categoria, escopo e descrição; campos inválidos interrompem o processamento com erro.
- P1: alerta de segurança, preservar evidência e escalar. P2: múltiplos dispositivos afetados, escalonar infraestrutura. P3: triagem de falha isolada ou validação de inventário.
- A regra é pedagógica e determinística; organizações reais devem definir matriz impacto × urgência, SLA e procedimentos próprios.
- Dados pessoais e senhas nunca fazem parte do inventário deste estudo. Nunca peça senhas em chamados.

## Exercícios para implementar

1. Adicionar CSV de mudanças de inventário, com trilha de auditoria e teste de idempotência.
2. Ampliar a matriz de prioridade com urgência explicitamente informada e atualizar testes.
3. Criar base de conhecimento para Windows, DNS, DHCP, Wi-Fi e hardware e registrar resultados sem executar comandos sobre máquinas reais.
4. Exportar relatório CSV de incidentes por fila, com totais reconciliados ao JSON.
5. Explicar o fluxo em entrevista: como normalizar chaves; por que validar inventário antes de investigar; quando e por que escalar ao N2.

## Estrutura

`inventory.py` contém o contrato, leitura e classificação; `data/` contém fixtures locais; `tests/` verifica validação, classificação, prioridade e CLI.
