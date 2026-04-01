from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from config import DOWNLOADS_TEMP, HEADLESS


def create_driver():
    chrome_options = Options()

    # Headless opcional (controlado por configuracao)
    if HEADLESS:
        chrome_options.add_argument("--headless=new")

    # Flags de estabilidade para ambiente de producao
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--window-size=1920,1080")

    # Menos ruido no console
    chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--disable-gcm")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-background-networking")
    chrome_options.add_argument("--disable-sync")
    chrome_options.add_argument("--disable-default-apps")
    chrome_options.add_argument("--disable-background-timer-throttling")
    chrome_options.add_argument("--disable-renderer-backgrounding")
    chrome_options.add_argument("--disable-backgrounding-occluded-windows")
    chrome_options.add_argument("--disable-features=OptimizationGuideModelDownloading,TranslateUI,MediaRouter")
    chrome_options.add_argument("--disable-ipc-flooding-protection")

    prefs = {
        "download.default_directory": str(DOWNLOADS_TEMP),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }
    chrome_options.add_experimental_option("prefs", prefs)

    service = Service(ChromeDriverManager().install())
    service.log_path = "NUL"

    return webdriver.Chrome(service=service, options=chrome_options)
