import os
import secrets
from flask import Flask, render_template, request, session, redirect, url_for
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
