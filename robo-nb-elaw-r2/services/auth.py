import logging
from datetime import datetime
from pathlib import Path
from time import sleep

from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config import PASSWORD, URL_INICIAL, URL_LOGOUT, USER

MAX_LOGIN_ATTEMPTS = 3
LOGIN_BACKOFF_SECONDS = {1: 0, 2: 5, 3: 10}

LOGIN_USER_LOCATOR = (By.ID, "fieldUser")
LOGIN_PASSWORD_LOCATOR = (By.ID, "fieldPassword")

LOGIN_FIELD_SELECTORS = [
    LOGIN_USER_LOCATOR,
    LOGIN_PASSWORD_LOCATOR,
    (By.CSS_SELECTOR, "input[type='password']"),
]

AUTHENTICATED_SELECTORS = [
    (By.CSS_SELECTOR, "li.profile-item .profile-name"),
    (By.CSS_SELECTOR, "a[href*='logout']"),
    (By.CSS_SELECTOR, ".navbar"),
    (By.CSS_SELECTOR, ".sidebar"),
    (By.CSS_SELECTOR, ".menu"),
    (By.CSS_SELECTOR, "[data-testid='dashboard']"),
]

LOGIN_ERROR_SELECTORS = [
    (By.CSS_SELECTOR, ".alert-danger"),
    (By.CSS_SELECTOR, ".error"),
    (By.CSS_SELECTOR, ".msgErro"),
    (By.CSS_SELECTOR, ".message-error"),
]

LOADER_SELECTORS = [
    (By.CSS_SELECTOR, ".loading"),
    (By.CSS_SELECTOR, ".loader"),
    (By.CSS_SELECTOR, ".spinner"),
    (By.CSS_SELECTOR, "[class*='loading']"),
    (By.CSS_SELECTOR, "[class*='spinner']"),
]

AUTH_URL_HINTS = (
    "homepage.elaw",
    "processoview.elaw",
    "/home",
    "/dashboard",
    "/portal",
    "/processo",
)


def _all_frames(driver):
    try:
        return driver.find_elements(By.TAG_NAME, "iframe") + driver.find_elements(By.TAG_NAME, "frame")
    except Exception:
        return []


def _switch_to_frame(driver, frame_index):
    driver.switch_to.default_content()
    if frame_index is None:
        return
    frames = _all_frames(driver)
    if frame_index < len(frames):
        driver.switch_to.frame(frames[frame_index])


def _find_first_visible_element(driver, locator):
    by, value = locator

    driver.switch_to.default_content()
    try:
        elements = driver.find_elements(by, value)
        for element in elements:
            if element.is_displayed():
                return None, element
    except Exception:
        pass

    frames = _all_frames(driver)
    for idx, frame in enumerate(frames):
        try:
            driver.switch_to.default_content()
            driver.switch_to.frame(frame)
            elements = driver.find_elements(by, value)
            for element in elements:
                if element.is_displayed():
                    return idx, element
        except Exception:
            continue

    driver.switch_to.default_content()
    return None, None


def _find_first_text(driver, selectors):
    for locator in selectors:
        frame_idx, element = _find_first_visible_element(driver, locator)
        if element is None:
            continue
        try:
            _switch_to_frame(driver, frame_idx)
            text = (element.text or "").strip()
            if text:
                return text
        except Exception:
            continue
    return ""


def _has_visible_element(driver, selectors) -> bool:
    for locator in selectors:
        _, element = _find_first_visible_element(driver, locator)
        if element is not None:
            return True
    return False


def wait_page_loaded(driver, timeout=30):
    wait = WebDriverWait(driver, timeout)

    wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
    wait.until(EC.visibility_of_element_located((By.TAG_NAME, "body")))

    def _loader_not_visible(d):
        for by, value in LOADER_SELECTORS:
            try:
                elements = d.find_elements(by, value)
                if any(el.is_displayed() for el in elements):
                    return False
            except Exception:
                continue
        return True

    wait.until(_loader_not_visible)


def _safe_page_context(driver) -> dict:
    context = {
        "url": "",
        "title": "",
        "error_text": "",
        "html_snippet": "",
        "screenshot": "",
        "html_file": "",
    }
    try:
        context["url"] = driver.current_url
    except Exception:
        pass
    try:
        context["title"] = driver.title
    except Exception:
        pass
    try:
        context["error_text"] = _find_first_text(driver, LOGIN_ERROR_SELECTORS)
    except Exception:
        pass
    try:
        html = driver.page_source or ""
        context["html_snippet"] = html[:1200].replace("\n", " ").replace("\r", " ")
    except Exception:
        pass
    return context


def _capture_login_debug(driver, prefix="login_error") -> dict:
    ctx = _safe_page_context(driver)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    logs_dir = Path(__file__).resolve().parent.parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    png_path = logs_dir / f"{prefix}_{ts}.png"
    html_path = logs_dir / f"{prefix}_{ts}.html"

    try:
        if driver.save_screenshot(str(png_path)):
            ctx["screenshot"] = str(png_path)
    except Exception:
        pass

    try:
        html_content = driver.page_source or ""
        html_path.write_text(html_content, encoding="utf-8", errors="replace")
        ctx["html_file"] = str(html_path)
    except Exception:
        pass

    return ctx


def _clear_login_state(driver):
    driver.switch_to.default_content()
    try:
        driver.delete_all_cookies()
    except Exception:
        pass
    try:
        driver.execute_script("window.localStorage.clear();")
    except Exception:
        pass
    try:
        driver.execute_script("window.sessionStorage.clear();")
    except Exception:
        pass


def wait_for_login_form(driver, timeout=30):
    wait_page_loaded(driver, timeout=timeout)

    def _locate_login_fields(d):
        user_frame, user_el = _find_first_visible_element(d, LOGIN_USER_LOCATOR)
        pass_frame, pass_el = _find_first_visible_element(d, LOGIN_PASSWORD_LOCATOR)
        if user_el is None or pass_el is None:
            return False
        if user_frame != pass_frame:
            return False
        return user_frame

    frame_idx = WebDriverWait(driver, timeout).until(_locate_login_fields)
    _switch_to_frame(driver, frame_idx)

    user_el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(LOGIN_USER_LOCATOR))
    pass_el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(LOGIN_PASSWORD_LOCATOR))
    return user_el, pass_el


def is_login_page(driver) -> bool:
    return _has_visible_element(driver, LOGIN_FIELD_SELECTORS)


def is_logged_in(driver) -> bool:
    current_url = ""
    try:
        current_url = (driver.current_url or "").lower()
    except Exception:
        pass

    login_url = "login" in current_url
    login_fields_present = is_login_page(driver)
    auth_element_present = _has_visible_element(driver, AUTHENTICATED_SELECTORS)
    auth_url_hint = any(hint in current_url for hint in AUTH_URL_HINTS)

    return (not login_fields_present) and (auth_element_present or auth_url_hint) and (not login_url)


def is_authenticated_page(driver) -> bool:
    return is_logged_in(driver)


def wait_for_authenticated_area(driver, timeout=30):
    wait_page_loaded(driver, timeout=timeout)
    wait = WebDriverWait(driver, timeout)

    def _authenticated_state(d):
        return is_logged_in(d)

    auth_condition = EC.any_of(
        EC.presence_of_element_located(AUTHENTICATED_SELECTORS[0]),
        EC.presence_of_element_located(AUTHENTICATED_SELECTORS[1]),
        _authenticated_state,
    )

    try:
        wait.until(auth_condition)
        wait.until(lambda d: is_logged_in(d))
    except TimeoutException:
        error_text = _find_first_text(driver, LOGIN_ERROR_SELECTORS)
        if error_text:
            raise RuntimeError(f"Falha de login detectada: {error_text}")
        raise

    return True


def _perform_login_once(driver, timeout=30):
    driver.get(URL_INICIAL)
    logging.info("[LOGIN] Pagina carregada")
    usuario, senha = wait_for_login_form(driver, timeout=timeout)

    # Re-busca os elementos para reduzir risco de stale element reference
    usuario = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(LOGIN_USER_LOCATOR))
    senha = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(LOGIN_PASSWORD_LOCATOR))

    usuario.clear()
    usuario.send_keys(USER)
    senha.clear()
    senha.send_keys(PASSWORD)

    logging.info("[LOGIN] Tentando autenticar")
    senha.submit()

    wait_for_authenticated_area(driver, timeout=timeout)
    logging.info("[LOGIN] Login confirmado")


def login(driver, timeout=30):
    last_exc = None

    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        backoff = LOGIN_BACKOFF_SECONDS.get(attempt, 0)
        logging.info(f"[LOGIN] Tentativa {attempt}/{MAX_LOGIN_ATTEMPTS}")

        if backoff > 0:
            sleep(backoff)

        _clear_login_state(driver)

        try:
            _perform_login_once(driver, timeout=timeout)
            logging.info("[OK] Login realizado com sucesso.")
            return True
        except TimeoutException as exc:
            last_exc = exc
            ctx = _capture_login_debug(driver)
            logging.error(
                "[ERRO] Timeout detectado - retry | "
                f"tentativa={attempt}/{MAX_LOGIN_ATTEMPTS} | "
                f"url={ctx['url']} | title={ctx['title']} | "
                f"erro_tela={ctx['error_text'] or 'n/a'} | "
                f"screenshot={ctx['screenshot'] or 'n/a'} | html={ctx['html_file'] or 'n/a'}"
            )
            if attempt == MAX_LOGIN_ATTEMPTS:
                raise
        except Exception as exc:
            last_exc = exc
            ctx = _capture_login_debug(driver)
            logging.exception(
                "[ERRO] Falha ao concluir autenticacao - retry | "
                f"tentativa={attempt}/{MAX_LOGIN_ATTEMPTS} | "
                f"url={ctx['url']} | title={ctx['title']} | "
                f"screenshot={ctx['screenshot'] or 'n/a'} | html={ctx['html_file'] or 'n/a'}"
            )
            if attempt == MAX_LOGIN_ATTEMPTS:
                raise

    if last_exc is not None:
        raise last_exc
    raise TimeoutException("Falha desconhecida durante login.")


def logout(driver):
    try:
        if driver is None:
            return
        _ = driver.current_url
        driver.get(URL_LOGOUT)
        logging.info("[LOGOUT] Logout executado.")
    except Exception as exc:
        logging.warning(f"Erro ao executar logout: {exc}")
