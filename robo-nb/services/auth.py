import requests
import base64
import re
from config import LOGIN_URL, PAYLOAD_LOGIN, LOGOUT_URL
from services.logger import logger

# Timeout padrão para requisições HTTP (30 segundos)
REQUEST_TIMEOUT = 30

def is_valid_base64(s):
    """Verifica se uma string é Base-64 válida."""
    if not s:
        return False
    
    # Remove espaços em branco, quebras de linha e tabs
    s = s.strip()
    
    # Base-64 só pode conter: A-Z, a-z, 0-9, +, / e = (padding)
    # Não pode conter espaços ou outros caracteres
    base64_pattern = re.compile(r'^[A-Za-z0-9+/]*={0,2}$')
    
    if not base64_pattern.match(s):
        return False
    
    # Tenta decodificar para verificar se é válido
    try:
        # Adiciona padding se necessário
        missing_padding = len(s) % 4
        if missing_padding:
            s += '=' * (4 - missing_padding)
        
        base64.b64decode(s, validate=True)
        return True
    except Exception:
        return False

def clean_base64_string(s):
    """Remove espaços em branco e caracteres inválidos de uma string Base-64."""
    if not s:
        return s
    
    # Remove todos os espaços em branco, quebras de linha, tabs, etc.
    s = re.sub(r'\s+', '', s)
    
    return s

def login():
    # Validar variáveis de ambiente antes de tentar fazer login
    if not LOGIN_URL:
        error_msg = "LOGIN_URL não está configurado. Verifique o arquivo .env"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not PAYLOAD_LOGIN or not all([
        PAYLOAD_LOGIN.get("CodCliente"),
        PAYLOAD_LOGIN.get("criptoId"),
        PAYLOAD_LOGIN.get("pass"),
    ]):
        error_msg = "Credenciais de login não estão configuradas. Verifique o arquivo .env"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Limpar e validar strings Base-64 (criptoId e pass)
    cripto_id = PAYLOAD_LOGIN.get("criptoId", "").strip()
    password = PAYLOAD_LOGIN.get("pass", "").strip()
    
    # Detectar valores de exemplo
    example_patterns = [
        "seu_", "example", "exemplo", "template", "placeholder",
        "coloque_aqui", "substitua", "your_", "insira"
    ]
    
    def is_example_value(value):
        """Verifica se o valor parece ser um exemplo/placeholder."""
        value_lower = value.lower()
        return any(pattern in value_lower for pattern in example_patterns)
    
    # Remover espaços em branco extras
    cripto_id_original = cripto_id
    password_original = password
    cripto_id = clean_base64_string(cripto_id)
    password = clean_base64_string(password)
    
    # Verificar se são valores de exemplo
    if is_example_value(cripto_id_original):
        error_msg = (
            "❌ ERRO: CRIPTO_ID contém um valor de exemplo/placeholder!\n"
            "Você precisa substituir 'seu_cripto_id_aqui' pelo valor real Base-64.\n"
            f"Valor atual: {cripto_id_original[:30]}...\n\n"
            "📝 INSTRUÇÕES:\n"
            "1. Abra o arquivo .env na pasta robots/robo-nb/\n"
            "2. Substitua CRIPTO_ID=seu_cripto_id_aqui pelo valor real\n"
            "3. Substitua PASSWORD=seu_password_aqui pelo valor real\n"
            "4. Os valores devem ser strings Base-64 válidas (sem espaços, apenas: A-Z, a-z, 0-9, +, /, =)"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if is_example_value(password_original):
        error_msg = (
            "❌ ERRO: PASSWORD contém um valor de exemplo/placeholder!\n"
            "Você precisa substituir 'seu_password_aqui' pelo valor real Base-64.\n"
            f"Valor atual: {password_original[:30]}...\n\n"
            "📝 INSTRUÇÕES:\n"
            "1. Abra o arquivo .env na pasta robots/robo-nb/\n"
            "2. Substitua CRIPTO_ID=seu_cripto_id_aqui pelo valor real\n"
            "3. Substitua PASSWORD=seu_password_aqui pelo valor real\n"
            "4. Os valores devem ser strings Base-64 válidas (sem espaços, apenas: A-Z, a-z, 0-9, +, /, =)"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Verificar se estão vazias
    if not cripto_id:
        error_msg = (
            "❌ ERRO: CRIPTO_ID está vazio!\n\n"
            "📝 SOLUÇÃO:\n"
            "1. Abra o arquivo .env na pasta robots/robo-nb/\n"
            "2. Configure CRIPTO_ID com o valor Base-64 real\n"
            "3. Exemplo: CRIPTO_ID=ABC123xyz... (sem aspas, sem espaços)"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not password:
        error_msg = (
            "❌ ERRO: PASSWORD está vazio!\n\n"
            "📝 SOLUÇÃO:\n"
            "1. Abra o arquivo .env na pasta robots/robo-nb/\n"
            "2. Configure PASSWORD com o valor Base-64 real\n"
            "3. Exemplo: PASSWORD=XYZ789abc... (sem aspas, sem espaços)"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Verificar se são muito curtas (Base-64 válido geralmente tem pelo menos alguns caracteres)
    if len(cripto_id) < 10:
        logger.warning(f"CRIPTO_ID parece muito curto ({len(cripto_id)} caracteres). Verifique se está correto.")
    
    if len(password) < 10:
        logger.warning(f"PASSWORD parece muito curto ({len(password)} caracteres). Verifique se está correto.")
    
    # Validar se são Base-64 válidas
    if not is_valid_base64(cripto_id):
        error_msg = (
            "❌ ERRO: CRIPTO_ID não é uma string Base-64 válida!\n\n"
            f"Valor recebido (primeiros 30 caracteres): {cripto_id_original[:30]}...\n\n"
            "📝 POSSÍVEIS PROBLEMAS:\n"
            "• Há espaços ou quebras de linha no valor\n"
            "• Contém caracteres inválidos (Base-64 só aceita: A-Z, a-z, 0-9, +, /, =)\n"
            "• O valor está vazio ou incorreto\n\n"
            "✅ SOLUÇÃO:\n"
            "1. Verifique o arquivo .env em robots/robo-nb/\n"
            "2. Certifique-se que CRIPTO_ID não tem espaços extras\n"
            "3. O valor deve ser uma string Base-64 válida completa"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    if not is_valid_base64(password):
        error_msg = (
            "❌ ERRO: PASSWORD não é uma string Base-64 válida!\n\n"
            f"Valor recebido (primeiros 30 caracteres): {password_original[:30]}...\n\n"
            "📝 POSSÍVEIS PROBLEMAS:\n"
            "• Há espaços ou quebras de linha no valor\n"
            "• Contém caracteres inválidos (Base-64 só aceita: A-Z, a-z, 0-9, +, /, =)\n"
            "• O valor está vazio ou incorreto\n\n"
            "✅ SOLUÇÃO:\n"
            "1. Verifique o arquivo .env em robots/robo-nb/\n"
            "2. Certifique-se que PASSWORD não tem espaços extras\n"
            "3. O valor deve ser uma string Base-64 válida completa"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Criar payload limpo
    clean_payload = {
        "CodCliente": PAYLOAD_LOGIN.get("CodCliente", "").strip(),
        "criptoId": cripto_id,
        "pass": password,
        "Global_Escritorio": PAYLOAD_LOGIN.get("Global_Escritorio", "").strip(),
        "Global_UsuarioLogado": PAYLOAD_LOGIN.get("Global_UsuarioLogado", "").strip(),
    }
    
    session = requests.Session()
    try:
        logger.info(f"Tentando fazer login em: {LOGIN_URL}")
        logger.debug(f"CodCliente: {clean_payload['CodCliente']}")
        logger.debug(f"criptoId (tamanho): {len(clean_payload['criptoId'])} caracteres")
        logger.debug(f"pass (tamanho): {len(clean_payload['pass'])} caracteres")
        
        response = session.post(LOGIN_URL, data=clean_payload, timeout=REQUEST_TIMEOUT)
        
        if response.status_code != 200:
            # Extrair mensagem de erro mais específica do HTML se possível
            error_detail = response.text
            
            # Tentar extrair mensagem de erro específica do HTML
            if "FormatException" in error_detail or "Base-64" in error_detail:
                logger.error("Erro: As credenciais criptografadas (CRIPTO_ID ou PASSWORD) não são Base-64 válidas.")
                logger.error("O servidor não conseguiu decodificar as credenciais.")
                logger.error("Verifique se o arquivo .env tem as variáveis corretas sem espaços extras ou caracteres inválidos.")
                raise ValueError(
                    "Erro de decodificação Base-64 no servidor. "
                    "Verifique se CRIPTO_ID e PASSWORD no arquivo .env estão corretos e são Base-64 válidos."
                )
            
            logger.error(f"Falha no login. Status: {response.status_code}")
            logger.error(f"Resposta do servidor (primeiros 500 caracteres): {error_detail[:500]}")
            
            raise Exception(f"Falha no login (status {response.status_code}): {error_detail[:200]}")
        
        logger.info("✅ Login realizado com sucesso!")
        return session
    except requests.Timeout:
        error_msg = f"Timeout ao tentar fazer login (mais de {REQUEST_TIMEOUT}s). Verifique sua conexão."
        logger.error(error_msg)
        raise Exception(error_msg)
    except requests.ConnectionError as e:
        error_msg = f"Erro de conexão ao tentar login: {e}. Verifique se o servidor está acessível."
        logger.error(error_msg)
        raise Exception(error_msg)
    except requests.RequestException as e:
        error_msg = f"Erro de requisição ao tentar login: {e}"
        logger.error(error_msg)
        raise Exception(error_msg)

def logout(session):
    if session:
        try:
            if not LOGOUT_URL:
                logger.warning("LOGOUT_URL não configurado, pulando logout")
                return
            
            response = session.get(LOGOUT_URL, timeout=REQUEST_TIMEOUT)
            if response.status_code == 200:
                logger.info("🚪 Logout realizado.")
            else:
                logger.error(f"Falha no logout. Status: {response.status_code} | Resposta: {response.text}")
        except requests.Timeout:
            logger.warning(f"Timeout ao tentar fazer logout (mais de {REQUEST_TIMEOUT}s)")
        except requests.RequestException as e:
            logger.warning(f"Erro de conexão ao tentar logout: {e}")
            # Não relança exceção no logout para não interromper o processo principal
