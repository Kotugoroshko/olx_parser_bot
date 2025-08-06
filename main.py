from olxparser import OLXParser
import asyncio



if __name__ == "__main__":
    url = "https://www.olx.ua/uk/list/q-ігровий-комп'ютер/"
    parser = OLXParser(url)
    asyncio.run(parser.parse())
    parser.save_ads()
    print(f"✅ Збережено {len(parser.ads)} оголошень у ads.json")


