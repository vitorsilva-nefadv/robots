# Guia Rápido - Robô eLaw

## 🚀 Início Rápido (5 minutos)

### 1. Instalação

```bash
# Instalar dependências
pip install -r requirements.txt
```

### 2. Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
USER=seu_usuario
PASSWORD=sua_senha
HEADLESS=true
HOUR=08
MINUTE=30
```

### 3. Execução

```bash
python main.py
```

## 📋 Checklist de Configuração

- [ ] Python 3.7+ instalado
- [ ] Chrome/Chromium instalado
- [ ] Dependências instaladas (`pip install -r requirements.txt`)
- [ ] Arquivo `.env` criado com credenciais
- [ ] Diretório de destino configurado (opcional)

## ⚙️ Variáveis Mínimas Necessárias

```env
USER=usuario          # OBRIGATÓRIO
PASSWORD=senha        # OBRIGATÓRIO
```

Todas as outras variáveis têm valores padrão.

## 📁 Onde os Arquivos São Salvos?

- **Relatório final:** Diretório configurado em `FINAL_DIR` (padrão: raiz do projeto)
- **Downloads temporários:** `downloads_temp/`
- **Logs:** `logs/robo-elaw.log`
- **Checkpoint:** `state.json` (na raiz)

## ⏰ Horário de Execução

- **Padrão:** 08:30 (todos os dias úteis)
- **Horário comercial:** Segunda a Sexta, 08:00 às 18:00
- **Fora do horário:** Solicita confirmação (15 segundos)

## 🔍 Verificar se Está Funcionando

1. **Execute o robô:**
   ```bash
   python main.py
   ```

2. **Verifique os logs:**
   ```bash
   # Windows
   type logs\robo-elaw.log
   
   # Linux/Mac
   cat logs/robo-elaw.log
   ```

3. **Procure por:**
   - ✅ `Execução OK.`
   - ✅ `Download concluído`
   - ✅ `Arquivo movido`

## 🐛 Problemas Comuns

### Erro: "USER/PASSWORD não definidos"
**Solução:** Crie o arquivo `.env` com as credenciais.

### Erro: ChromeDriver não encontrado
**Solução:** O webdriver-manager instala automaticamente. Aguarde ou execute:
```bash
pip install --upgrade webdriver-manager
```

### Execução não inicia
**Verifique:**
- Está dentro do horário comercial?
- Sistema está rodando?
- Logs mostram algum erro?

## 📞 Próximos Passos

- Leia o [README.md](README.md) para documentação completa
- Consulte [DOCUMENTACAO_TECNICA.md](DOCUMENTACAO_TECNICA.md) para detalhes técnicos

---

**Dúvidas?** Consulte a seção de Troubleshooting no README.md

