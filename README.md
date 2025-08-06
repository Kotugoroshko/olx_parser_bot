# OLX Advertisement Scraper (Python Selenium Parser)

## Overview

This project is a **web scraper for OLX advertisements** using Python and Selenium. It automates a Chrome browser (via the **undetected-chromedriver**) to navigate OLX search result pages, gather details of each advertisement, and save the data in a structured format. The scraper can log into an OLX account (optional, for retrieving contact numbers), scroll through multiple result pages, and extract key information from each ad (title, description, price, location, contact phone, and URL).

## Features

- **Automated OLX Login** using credentials from `access.json`
- **Multi-page Parsing** with automatic next-page navigation
- **Ad Details Extraction**: title, description, location, price, contact phone, and URL
- **Concurrent Scraping** with `asyncio` and `ThreadPoolExecutor`
- **Data Export** to `ads.json`
- **Stealth Mode** via `undetected-chromedriver` and random User-Agent
- **Session Persistence** using a Chrome profile directory

## Requirements

- Python 3.8+
- Google Chrome installed
- OLX account (optional for phone number scraping)
- Install dependencies:
```bash
pip install undetected-chromedriver selenium fake-useragent
```
Setup:
Clone or download the project.

Create an access.json file:

json access.json:

{
    "email": "your_email@example.com",
    "password": "your_password"
}
Ensure Chrome is installed and accessible.

Usage:

import asyncio
from olxparser import OLXParser, login_olx

search_url = "https://www.olx.ua/d/uk/elektronika/"
parser = OLXParser(search_url)

if login_olx(parser.driver, "access.json"):
    print("Logged in successfully")
else:
    print("Proceeding without login")

asyncio.run(parser.parse())
parser.save_ads("ads.json")
Output
Example ads.json:

json ads.json:

[
    {
        "title": "PlayStation 5 Console – 825GB, Like New",
        "description": "Selling a barely used PS5...",
        "location": "Kyiv, Ukraine",
        "price": "12 000 UAH",
        "contacts": ["+380123456789"],
        "url": "https://www.olx.ua/d/uk/obyavlenie/playstation-5-console-IDxxxxxx.html"
    }
]
Notes
OLX may block or rate-limit scraping

Site updates may require selector adjustments

Persistent profile avoids re-login

Disclaimer
For educational use only. Follow OLX's Terms of Service.
