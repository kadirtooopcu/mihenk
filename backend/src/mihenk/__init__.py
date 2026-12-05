"""Mihenk: AI ajanları için indirect prompt injection test platformu."""

import os
import sys

__version__ = "0.2.0"

# Windows "Akıllı Uygulama Denetimi" imzasız C uzantılarını engelleyebiliyor; SQLAlchemy'nin
# saf Python yoluna düşmesini sağlar (yalnızca biraz daha yavaş, davranış aynı).
if sys.platform == "win32":
    os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT_RUNTIME", "1")
