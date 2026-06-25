#!/usr/bin/env python3
"""
Генератор PDF-счетов из CSV/JSON данных и HTML-шаблонов.

Читает файлы данных из директории /data, HTML-шаблоны из /templates,
позволяет пользователю выбрать данные и шаблон, а затем сгенерировать PDF
по конкретному invoice_id.

Генерация PDF выполняется через pdfkit (wkhtmltopdf).
"""

import json
import os
import subprocess
import sys
import warnings
from pathlib import Path

import pandas as pd
import pdfkit

# ─── Конфигурация ───────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "output"

# ─── Поиск wkhtmltopdf ──────────────────────────────────────────────────────
# pdfkit требует wkhtmltopdf. Ищем в стандартных местах установки.
_WKHTML_PATH = None
for _p in [
    "C:/Program Files/wkhtmltopdf/bin/wkhtmltopdf.exe",
    "C:/Program Files (x86)/wkhtmltopdf/bin/wkhtmltopdf.exe",
]:
    if Path(_p).exists():
        _WKHTML_PATH = _p
        break

if _WKHTML_PATH:
    _config = pdfkit.configuration(wkhtmltopdf=_WKHTML_PATH)
else:
    _config = None

# ─── Вспомогательные функции ────────────────────────────────────────────────


def clear_screen() -> None:
    """Очищает экран терминала (кросс-платформенно)."""
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title: str) -> None:
    """Выводит заголовок с рамкой."""
    width = 60
    print("=" * width)
    print(f"  {title:^56}")
    print("=" * width)


def print_menu(items: list[str]) -> None:
    """Выводит нумерованный список."""
    for i, item in enumerate(items, 1):
        print(f"  {i:>2}. {item}")
    print()


def get_user_choice(prompt: str, max_val: int) -> int:
    """Запрашивает у пользователя число от 1 до max_val."""
    while True:
        try:
            choice = int(input(prompt).strip())
            if 1 <= choice <= max_val:
                return choice
            print(f"  [X] Введите число от 1 до {max_val}.")
        except ValueError:
            print("  [X] Пожалуйста, введите целое число.")


# ─── Загрузка данных ────────────────────────────────────────────────────────


def discover_data_files() -> list[Path]:
    """Ищет все .csv и .json файлы в DATA_DIR."""
    files = []
    for ext in ("*.csv", "*.json"):
        files.extend(sorted(DATA_DIR.glob(ext)))
    return files


def load_data(file_path: Path) -> pd.DataFrame:
    """Загружает CSV или JSON в pandas DataFrame."""
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(file_path)
    elif ext == ".json":
        with open(file_path, encoding="utf-8") as f:
            raw = json.load(f)
        return pd.DataFrame(raw)
    else:
        raise ValueError(f"Неподдерживаемый формат: {ext}")


def discover_templates() -> list[Path]:
    """Ищет все .html файлы в TEMPLATES_DIR."""
    return sorted(TEMPLATES_DIR.glob("*.html"))


def read_template(path: Path) -> str:
    """Читает содержимое HTML-шаблона."""
    return path.read_text(encoding="utf-8")


def render_template(template: str, data: dict) -> str:
    """Простая подстановка {{ key }} в шаблоне без Jinja2."""
    result = template
    for key, value in data.items():
        result = result.replace("{{ " + key + " }}", str(value))
        result = result.replace("{{" + key + "}}", str(value))
    return result


# ─── Генерация PDF ──────────────────────────────────────────────────────────


def generate_pdf(html_content: str, output_path: Path) -> None:
    """Генерирует PDF из HTML через pdfkit (wkhtmltopdf)."""
    options = {
        "encoding": "UTF-8",
        "enable-local-file-access": None,
        "no-outline": None,
    }
    kwargs = {"options": options}
    if _config is not None:
        kwargs["configuration"] = _config
    pdfkit.from_string(html_content, str(output_path), **kwargs)


def open_pdf(path: Path) -> None:
    """Открывает PDF в системной программе (кроссплатформенно)."""
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=True)
        else:
            subprocess.run(["xdg-open", str(path)], check=True)
    except Exception as e:
        print(f"  [!] Не удалось открыть PDF: {e}")


# ─── Главное меню ───────────────────────────────────────────────────────────


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    while True:
        clear_screen()
        print_header("ГЕНЕРАТОР PDF-СЧЕТОВ")

        # Шаг 1: выбор файла данных
        data_files = discover_data_files()
        if not data_files:
            print("  [X] В директории /data нет CSV или JSON файлов.")
            input("\n  Нажмите Enter для выхода...")
            return

        print("  Доступные файлы с данными:")
        print_menu([f.name for f in data_files])
        df_choice = get_user_choice("  Выберите файл данных (номер): ", len(data_files))
        selected_file = data_files[df_choice - 1]

        # Шаг 2: выбор шаблона
        templates = discover_templates()
        if not templates:
            print("  [X] В директории /templates нет HTML-шаблонов.")
            input("\n  Нажмите Enter для выхода...")
            return

        print("\n  Доступные HTML-шаблоны:")
        print_menu([t.name for t in templates])
        tmpl_choice = get_user_choice("  Выберите шаблон (номер): ", len(templates))
        selected_template = templates[tmpl_choice - 1]

        # Шаг 3: загрузка данных
        print(f"\n  [>>] Загружаю: {selected_file.name} ...")
        df = load_data(selected_file)

        if "invoice_id" not in df.columns:
            print("  [X] В файле нет колонки 'invoice_id'.")
            input("\n  Нажмите Enter, чтобы продолжить...")
            continue

        # Шаг 4: выбор invoice_id
        invoice_ids = df["invoice_id"].tolist()
        print(f"\n  Доступные счета (invoice_id):")
        print_menu(invoice_ids)
        inv_choice = get_user_choice("  Выберите счёт (номер): ", len(invoice_ids))
        selected_invoice = invoice_ids[inv_choice - 1]

        # Шаг 5: получение данных строки
        row = df[df["invoice_id"] == selected_invoice].iloc[0].to_dict()
        # Преобразуем все значения в строки для шаблона
        row = {k: str(v) for k, v in row.items()}

        # Шаг 6: генерация PDF
        print(f"\n  [*] Генерирую PDF для счёта {selected_invoice} ...")
        template_html = read_template(selected_template)
        rendered = render_template(template_html, row)

        output_filename = f"invoice_{selected_invoice}.pdf"
        output_path = OUTPUT_DIR / output_filename
        generate_pdf(rendered, output_path)
        print(f"  [OK] PDF сохранён: {output_path}")

        # Шаг 7: открыть PDF
        print("  [PDF] Открываю PDF...")
        open_pdf(output_path)

        # Шаг 8: предложить ещё раз
        print()
        again = input("  Сгенерировать ещё один PDF? (д/Н): ").strip().lower()
        if again not in ("д", "да", "y", "yes"):
            print("\n  [*] До свидания!")
            break


if __name__ == "__main__":
    main()