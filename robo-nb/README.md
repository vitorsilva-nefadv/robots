# Robô NB - Automação de Relatórios

## 📋 Descrição

O **Robô NB** é uma aplicação Python automatizada que realiza o download periódico de relatórios do sistema **elawio.com.br**. O robô executa automaticamente durante o horário comercial, fazendo login no sistema, gerando dois tipos de relatórios (Prazo e Publicação) e salvando-os localmente em formato Excel.

## 🎯 Funcionalidades

- ✅ Autenticação automática no sistema elawio.com.br
- ✅ Geração e download de relatórios:
  - **Relatório de Prazo** (Controladoria - Prazo)
  - **Relatório de Publicação** (Controladoria - Publicação)
- ✅ Execução automática em intervalos configuráveis
- ✅ Controle de horário de execução (Segunda a Sexta, 8h às 18h)
- ✅ Sistema de logging completo
- ✅ Tratamento de erros e exceções
- ✅ Contagem automática de linhas nos relatórios baixados

## 📁 Estrutura do Projeto

```
robo-nb/
├── main.py                          # Arquivo principal de execução
├── config.py                        # Configurações e constantes
├── requirements.txt                 # Dependências do projeto
├── services/
│   ├── auth.py                      # Serviço de autenticação (login/logout)
│   ├── logger.py                    # Sistema de logging
│   ├── utils.py                     # Funções utilitárias
│   └── reports/
│       ├── report_prazo.py          # Geração e download do relatório de prazo
│       └── report_publicacao.py     # Geração e download do relatório de publicação
└── relatorios/                      # Pasta onde os relatórios são salvos
    ├── prazo/
    │   └── relatorio_prazo.xlsx
    ├── publicacao/
    │   └── relatorio_publicacao.xlsx
    └── Logs.log                     # Arquivo de log
```

## 🚀 Instalação

### Pré-requisitos

- Python 3.7 ou superior
- Windows (o código utiliza `msvcrt` que é específico do Windows)

### Passos de Instalação

#### Opção 1: Instalação Automática (Recomendado para Windows)

Execute o script de instalação:

```bash
install.bat
```

O script tentará diferentes abordagens automaticamente para resolver problemas de compilação.

#### Opção 2: Instalação Manual

1. **Clone ou baixe o projeto:**
   ```bash
   cd C:\Projetos\robo-nb
   ```

2. **Crie um ambiente virtual (recomendado):**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

   ⚠️ **Problema com compilação?** Se encontrar erro relacionado ao Visual Studio Build Tools ao instalar pandas/numpy:
   - Consulte [SOLUCAO_ERRO_INSTALACAO.md](SOLUCAO_ERRO_INSTALACAO.md) para soluções detalhadas
   - Ou use o arquivo alternativo: `pip install -r requirements_windows.txt`

## ⚙️ Configuração

As configurações principais estão no arquivo `config.py`:

```python
# Intervalos de tempo
ESPERA_POLLING = 2              # Segundos entre tentativas de download
INTERVALO = 5                    # Minutos de verificação fora do horário
INTERVALO_EXECUCAO = 10          # Minutos entre execuções do robô

# URLs do sistema
LOGIN_URL = "https://reports.elawio.com.br/Auth/LoginClient"
LOGOUT_URL = "https://reports.elawio.com.br/Auth/LogOut"

# Credenciais de login
PAYLOAD_LOGIN = {
    "CodCliente": "198",
    "criptoId": "...",
    "pass": "...",
    "Global_Escritorio": "1,2,3,4,5,6,7,8",
    "Global_UsuarioLogado": "26354"
}
```

⚠️ **Importante:** As credenciais de login estão hardcoded no arquivo `config.py`. Para maior segurança, considere usar variáveis de ambiente ou um arquivo `.env`.

## 🏃 Execução

### Execução Manual

Execute o arquivo principal:

```bash
python main.py
```

### Execução Automática

O robô executa automaticamente em loop:

- **Horário comercial (Seg-Sex, 8h-18h):** Executa automaticamente a cada `INTERVALO_EXECUCAO` minutos
- **Fora do horário:** Verifica a cada `INTERVALO` minutos e pergunta se deseja executar manualmente

## 📊 Relatórios Gerados

### 1. Relatório de Prazo (ID: 52519)

**Localização:** `relatorios/prazo/relatorio_prazo.xlsx`

**Período:** 01/01/ano_atual até a data atual

**Colunas incluídas:**
- Informações do processo (ID, protocolo, NPC, distribuição)
- Partes envolvidas (cliente, adversa, CPF/CNPJ)
- Localização (estado, cidade, juizado)
- Informações de compromisso (tipo, subtipo, status, data, hora)
- Contagem de prazo (início, automático)
- Revisão e conclusão
- Protocolo e sugestões
- Valor da causa

### 2. Relatório de Publicação (ID: 52525)

**Localização:** `relatorios/publicacao/relatorio_publicacao.xlsx`

**Período:** 01/01/ano_atual até a data atual

**Colunas incluídas:**
- Data do diário e recebimento
- Classificação da publicação
- Informações do processo (número, NPC, ID)
- Diário e responsável
- Status e observações
- Conteúdo e nomes encontrados
- Tratamento e providências
- Intimações eletrônicas
- Tipo de ação e marcação

## 📝 Sistema de Logging

O sistema de logging registra todas as operações em:

- **Arquivo:** `relatorios/Logs.log`
- **Console:** Saída padrão do terminal

**Níveis de log:**
- `INFO`: Operações normais (login, download, sucesso)
- `ERROR`: Erros e falhas
- `WARNING`: Avisos do sistema

**Exemplo de log:**
```
2025-01-XX XX:XX:XX [INFO] ✅ Login realizado com sucesso!
2025-01-XX XX:XX:XX [INFO] Relatório 'Controladoria - Prazo' solicitado, aguardando processamento...
2025-01-XX XX:XX:XX [INFO] Excel baixado com sucesso: relatorios\prazo\relatorio_prazo.xlsx
2025-01-XX XX:XX:XX [INFO] Relatório 'Controladoria - Prazo' contém 1234 linhas.
```

## 🔧 Dependências Principais

- **requests**: Requisições HTTP para autenticação e download
- **pandas**: Manipulação e análise de dados Excel
- **openpyxl**: Leitura/escrita de arquivos Excel
- **selenium**: Automação web (instalado mas não utilizado no código atual)
- **beautifulsoup4**: Parsing HTML (instalado mas não utilizado no código atual)

## 🔄 Fluxo de Execução

1. **Inicialização**
   - Verifica horário atual
   - Se dentro do horário comercial → executa automaticamente
   - Se fora do horário → pergunta ao usuário

2. **Autenticação**
   - Faz login no sistema elawio.com.br
   - Mantém sessão ativa durante toda a execução

3. **Geração de Relatórios**
   - Acessa página de filtros do relatório
   - Envia payload com filtros e colunas selecionadas
   - Aguarda processamento do servidor

4. **Download**
   - Verifica periodicamente se o arquivo está pronto
   - Baixa o arquivo Excel quando disponível
   - Salva na pasta correspondente

5. **Validação**
   - Conta o número de linhas do arquivo baixado
   - Registra no log

6. **Finalização**
   - Faz logout do sistema
   - Registra tempo total de execução
   - Aguarda próximo intervalo

## ⚠️ Tratamento de Erros

O sistema possui tratamento de erros para:

- **Falha de conexão:** Erros de rede são capturados e logados
- **Falha de autenticação:** Login inválido interrompe a execução
- **Arquivo em uso:** Tenta novamente se o arquivo estiver aberto
- **Timeout de download:** Verifica periodicamente até o arquivo estar pronto
- **Erros gerais:** Qualquer exceção é capturada e logada sem interromper o loop principal

## 🔒 Segurança

⚠️ **Atenção:** As credenciais de login estão armazenadas em texto plano no arquivo `config.py`. 

**Recomendações:**
- Use variáveis de ambiente para credenciais sensíveis
- Implemente um arquivo `.env` com `python-dotenv`
- Não commite credenciais em repositórios públicos
- Considere usar criptografia para dados sensíveis

## 🐛 Troubleshooting

### Problema: "Falha no login"
- Verifique se as credenciais em `config.py` estão corretas
- Verifique conexão com a internet
- Verifique se o sistema elawio.com.br está acessível

### Problema: "Arquivo ainda não pronto"
- O servidor pode estar processando o relatório
- Aumente o valor de `ESPERA_POLLING` em `config.py`
- Verifique se o relatório não está muito grande

### Problema: "PermissionError" ao salvar
- Feche o arquivo Excel se estiver aberto
- Verifique permissões de escrita na pasta
- O sistema tentará novamente automaticamente

### Problema: Robô não executa automaticamente
- Verifique se está dentro do horário comercial (Seg-Sex, 8h-18h)
- Verifique o valor de `INTERVALO_EXECUCAO` em `config.py`
- Verifique os logs em `relatorios/Logs.log`

### Problema: "FileNotFoundError: No such file or directory: 'relatorios\\Logs.log'"
- ✅ **Corrigido!** A pasta `relatorios` agora é criada automaticamente
- Se ainda ocorrer, crie manualmente: `mkdir relatorios`
- Ou atualize para a versão mais recente do código

## 📈 Melhorias Futuras

- [ ] Usar variáveis de ambiente para credenciais
- [ ] Adicionar suporte para Linux/Mac (remover dependência de `msvcrt`)
- [ ] Implementar notificações por email quando houver erros
- [ ] Adicionar interface gráfica (GUI)
- [ ] Implementar agendamento mais flexível (cron-like)
- [ ] Adicionar comparação entre relatórios (detectar mudanças)
- [ ] Implementar backup automático dos relatórios
- [ ] Adicionar métricas e estatísticas de execução

## 👥 Contribuição

Para contribuir com o projeto:

1. Faça um fork do repositório
2. Crie uma branch para sua feature (`git checkout -b feature/MinhaFeature`)
3. Commit suas mudanças (`git commit -m 'Adiciona MinhaFeature'`)
4. Push para a branch (`git push origin feature/MinhaFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto é de uso interno. Todos os direitos reservados.

## 📞 Suporte

Para questões ou problemas:
- Verifique os logs em `relatorios/Logs.log`
- Revise a documentação acima
- Entre em contato com a equipe de desenvolvimento

---

**Última atualização:** Janeiro 2025

