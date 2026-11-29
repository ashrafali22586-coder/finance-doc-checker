"""Tests never touch the real Google Sheet: force CSV mode before api.app is imported.

python-dotenv does not override variables that are already set, so the empty value wins over .env.
"""
import os

os.environ["GOOGLE_SHEET_ID"] = ""
