import pandas as pd

sheets = pd.read_excel(r"C:\sql_dashboard\data\online_retail_II.xlsx",
                       sheet_name=None, dtype=str)   # все листы, всё как текст

for name, df in sheets.items():
    out = rf"C:\sql_dashboard\data\{name.replace(' ', '_')}.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    print(out, len(df))