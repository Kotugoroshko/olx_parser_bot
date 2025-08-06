import json
import os
import asyncio
import undetected_chromedriver as uc
from concurrent.futures import ThreadPoolExecutor
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from advertisement import Advertisement
from fake_useragent import UserAgent


def login_olx(driver, credentials_file):
    """Авторизація в OLX за даними з JSON"""
    
    if not os.path.exists(credentials_file):
        raise FileNotFoundError(f"❌ Файл {credentials_file} не знайдено")

    with open(credentials_file, "r", encoding="utf-8") as f:
        try:
            creds = json.load(f)
        except json.JSONDecodeError:
            raise ValueError(f"❌ Файл {credentials_file} порожній або має невалідний JSON")

    email = creds.get("email")
    password = creds.get("password")
    if not email or not password:
        raise ValueError("❌ У файлі access.json немає email або password")
    # 2. Відкриваємо сторінку входу
    driver.get("https://www.olx.ua/")
    
    try:
        log_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'css-12l1k7f'))
        )
        log_button.click()
        # 3. Чекаємо форму логіну
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "username"))
        )
        
        # 4. Заповнюємо дані
        driver.find_element(By.NAME, "username").send_keys(email)
        driver.find_element(By.NAME, "password").send_keys(password)

        # 5. Натискаємо кнопку входу
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        # 6. Чекаємо завершення входу (перевіряємо, що є меню акаунта)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a[data-testid='myaccount-link']"))
        )

        print("✅ Успішний вхід в OLX")
        return True

    except TimeoutException:
        print("❌ Не вдалося авторизуватись. Перевір логін/пароль або зміни у верстці.")
        return False

def is_logged_in(driver):
    if len(driver.find_elements(By.NAME, "username")) == 0:
        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a[data-testid='myaccount-link']"))
            )
            return True
        except TimeoutException:
            return False
    return False

class OLXParser:
    """Парсер оголошень OLX з використанням Selenium та асинхронного виконання"""

    def __init__(self, search_url, profile_dir="olx_profile"):
        self.search_url = search_url
        self.profile_dir = os.path.abspath(profile_dir)
        self.driver = self.init_driver()
        self.ads = []

    def init_driver(self):

        if not os.path.exists(self.profile_dir):
            os.makedirs(self.profile_dir)
        """Ініціалізація драйвера Selenium з налаштуваннями"""
        user_agent = UserAgent(platforms='desktop', min_version=120.0).random

        options = uc.ChromeOptions()
        prefs = {"profile.managed_default_content_settings.images": 2}
        options.add_experimental_option("prefs", prefs)
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"--user-data-dir={self.profile_dir}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--start-maximized")
        options.add_argument(f'--user-agent={user_agent}')

        driver = uc.Chrome(options=options)
        # if not is_logged_in(driver):
        #     print("🔑 Авторизація в OLX...")
        #     login_olx(driver, credentials_file="access.json")

        return driver

    def get_ads_links_from_page(self):
        """Отримання всіх лінків на оголошення з поточної сторінки"""
        try:
            ad_elements = WebDriverWait(self.driver, 5).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, 'a.css-1tqlkj0'))
            )
            return [el.get_attribute("href") for el in ad_elements]
        except TimeoutException:
            return []

    def parse_single_ad(self, ad_url):
        """Парсинг однієї сторінки оголошення (в окремому потоці)"""
        driver = self.init_driver()
        driver.get(ad_url)

        ad = Advertisement()
        ad.title = self.get_text_safe(driver, By.CSS_SELECTOR, 'div[data-cy="offer_title"]')
        print(f"Parsing ad: {ad.title}")
        ad.description = self.get_text_safe(driver, By.CSS_SELECTOR, 'div[data-cy="ad_description"]')
        print(f"Description: {ad.description[:50]}...")  # Лог для перевірки
        ad.location = self.get_text_safe(driver, By.CLASS_NAME, 'css-13l8eec')
        print(f"Location: {ad.location}")
        ad.price = self.get_text_safe(driver, By.CSS_SELECTOR, 'div[data-testid="ad-price-container"]')
        print(f"Price: {ad.price}")
        ad.contacts = self.get_ad_contacts(driver)
        print(f"Contacts: {ad.contacts}")
        ad.url = ad_url

        driver.quit()
        return ad

    def get_text_safe(self, driver, by, selector):
        """Отримання тексту з перевіркою"""
        try:
            elem = WebDriverWait(driver, 3, poll_frequency=2).until(
                EC.presence_of_element_located((by, selector))
            )
            return elem.text.strip()
        except TimeoutException:
            return ""

    def get_ad_contacts(self, driver):
        """Отримання телефону продавця"""
        try:
            contact_btn = WebDriverWait(driver, 5, poll_frequency=2).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[data-testid="show-phone"]'))
            )
            driver.execute_script("arguments[0].click();", contact_btn)

            phone_elem = WebDriverWait(driver, 5, poll_frequency=2).until(
                EC.presence_of_element_located((By.XPATH, '//a[starts-with(@href,"tel:")] | //span[@data-testid="phone-number"]'))#By.CSS_SELECTOR, 'a[href^="tel:"]'
            )
            phone = phone_elem.get_attribute("href").replace("tel:", "")
            return [phone]
        except TimeoutException:
            print("⚠ Телефон не знайдено або не з’явився")
            return []

    async def parse(self):
        """Асинхронний парсинг усіх сторінок"""
        self.driver.get(self.search_url)
        print(f"Start parsing {self.search_url}")

        page = 1
        executor = ThreadPoolExecutor(max_workers=5)

        while True:
            print(f"[ Page {page} ]".center(80, "#"))
            ad_links = self.get_ads_links_from_page()
            if not ad_links:
                break

            loop = asyncio.get_event_loop()
            tasks = [loop.run_in_executor(executor, self.parse_single_ad, link) for link in ad_links]
            results = await asyncio.gather(*tasks)

            for ad in results:
                self.ads.append(ad)

            # Перехід на наступну сторінку
            try:
                WebDriverWait(self.driver, 10).until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, "span.css-a3opto"))
                )

                # Клікаємо через JS для надійності
                next_page_elem = self.driver.find_element(By.CSS_SELECTOR, 'a[data-testid="pagination-forward"]')
                self.driver.execute_script("arguments[0].click();", next_page_elem)
                current_url = self.driver.current_url
                next_page_elem.click()
                WebDriverWait(self.driver, 5).until(EC.url_changes(current_url))
                page += 1
            except TimeoutException:
                break
            except Exception as e:
                print(f"Error navigating to next page: {e}")
                break

            

    def save_ads(self, filename='ads.json'):
        """Збереження у JSON"""
        ads = [ad.to_dict() for ad in self.ads]
        with open(filename, 'w', encoding='utf-8') as file:
            json.dump(ads, file, indent=4, ensure_ascii=False)

