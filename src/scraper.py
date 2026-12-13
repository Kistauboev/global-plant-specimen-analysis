import re
import pandas as pd
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

URL = "https://collections.nmnh.si.edu/search/botany/?q=fm+rosaceae"

TARGET = 500
all_records = []

pattern = (
    r"([^\n]+),\s*\(([^)\n]+)\)\n"
    r"Kind of Object:\s*([^\n]+)\n"
    r"Collection:\s*([^\n]+)\n"
    r"(?:[^\n]*\n)*?"
    r"US Catalog No\.:\s*(\d+)\s*Barcode:\s*(\d+)"
)

driver = webdriver.Chrome()
driver.maximize_window()
wait = WebDriverWait(driver, 30)

try:
    driver.get(URL)

    wait.until(
        lambda d: "US Catalog No." in
        d.find_element(By.TAG_NAME, "body").text
    )

    page = 1

    while len(all_records) < TARGET:

        text = driver.find_element(By.TAG_NAME, "body").text
        records = re.findall(pattern, text)

        if not records:
            raise RuntimeError("No records extracted")

        all_records.extend(records)

        print(f"Page {page}: {len(records)} records")
        print(f"Total collected: {len(all_records)}")

        if len(all_records) >= TARGET:
            break

        first_barcode = records[0][-1]

        buttons = driver.find_elements(
            By.CSS_SELECTOR, "button.x-tbar-page-next"
        )

        next_button = next(
            (b for b in buttons
             if b.is_displayed() and b.is_enabled()),
            None
        )

        if next_button is None:
            raise RuntimeError("Next button not found")

        driver.execute_script(
            "arguments[0].click();", next_button
        )

        wait.until(
            lambda d:
            "US Catalog No." in
            d.find_element(By.TAG_NAME, "body").text
            and first_barcode not in
            d.find_element(By.TAG_NAME, "body").text
        )

        page += 1

    columns = [
        "scientific_name",
        "family",
        "object_type",
        "collection_info",
        "catalog_number",
        "barcode"
    ]

    df = pd.DataFrame(all_records, columns=columns)
    df = df.drop_duplicates(subset=["barcode"])
    df = df.head(TARGET)

    data_dir = Path(__file__).resolve().parents[1] / "data"
    data_dir.mkdir(exist_ok=True)

    output_path = data_dir / "raw_data.csv"

    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"\nTotal saved: {len(df)}")
    print(f"CSV saved to: {output_path}")

except Exception as e:
    print(f"Error: {type(e).__name__}: {e}")

finally:
    driver.quit()