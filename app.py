import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv
from groq import Groq
from flask import Flask, render_template, request

# Load environment variables
load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise Exception("GROQ_API_KEY not found in .env file")

# Groq Client
client = Groq(api_key=API_KEY)

# Database
engine = create_engine("sqlite:///business.db")

# Flask App
app = Flask(__name__)


# --------------------------
# AI Function
# --------------------------
def ask_ai(prompt):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content


# --------------------------
# Database Schema
# --------------------------
def get_schema():
    df = pd.read_sql(
        "SELECT * FROM orders LIMIT 3",
        engine
    )

    return f"""
Table: orders

Columns:
{list(df.columns)}

Sample Data:

{df.to_string(index=False)}
"""
# --------------------------
# SQL Generation
# --------------------------
def generate_sql(question, schema):

    prompt = f"""
You are an expert SQLite SQL developer.

Database Schema:

{schema}

Write ONLY a valid SQLite SQL query.

Do not include explanations.
Do not include markdown.

Question:

{question}
"""

    sql = ask_ai(prompt).strip()

    sql = (
        sql.replace("```sql", "")
           .replace("```", "")
           .strip()
    )

    return sql


# --------------------------
# Execute SQL
# --------------------------
def run_query(sql):
    return pd.read_sql(sql, engine)


# --------------------------
# Business Insight
# --------------------------
def explain_result(question, result_df):

    prompt = f"""
Question:
{question}

Query Result:

{result_df.to_string(index=False)}

You are a business analyst.

Explain the result in 2-3 simple sentences for a manager.
"""

    return ask_ai(prompt)


@app.route("/", methods=["GET", "POST"])
def home():

    question = ""
    sql = ""
    table = ""
    insight = ""

    if request.method == "POST":

        question = request.form["question"]

        schema = get_schema()

        sql = generate_sql(question, schema)

        result = run_query(sql)

        table = result.to_html(
            classes="table table-striped",
            index=False
        )

        insight = explain_result(
            question,
            result
        )

    return render_template(
        "index.html",
        question=question,
        sql=sql,
        table=table,
        insight=insight
    )


if __name__ == "__main__":
    app.run(debug=True)