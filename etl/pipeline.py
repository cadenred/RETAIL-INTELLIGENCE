"""ETL for UCI Online Retail (Excel) and normalized CSV files."""
import argparse, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import select, delete
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.db import Base, engine, SessionLocal
from backend.models import DimDate, DimProduct, DimCustomer, DimStore, FactSales

REQUIRED={'invoice_id','invoice_date','customer_id','store_id','product_id','quantity','unit_price'}

def read_source(path):
    path=Path(path)
    if path.suffix.lower() in {'.xlsx','.xls'}:
        raw=pd.read_excel(path, sheet_name=0)
        raw=raw.rename(columns={'InvoiceNo':'invoice_id','StockCode':'product_id','Description':'product_name','Quantity':'quantity','InvoiceDate':'invoice_date','UnitPrice':'unit_price','CustomerID':'customer_id','Country':'store_id'})
    else:
        raw=pd.read_csv(path)
    return raw

def prepare(path):
    df=read_source(path)
    missing=REQUIRED-set(df.columns)
    if missing: raise ValueError(f'Missing required columns: {sorted(missing)}')
    if 'product_name' not in df: df['product_name']=df['product_id'].astype(str)
    if 'category' not in df: df['category']='Unclassified (not supplied by source)'
    df['invoice_id']=df.invoice_id.astype(str).str.strip()
    # UCI marks cancelled invoices with a leading C. Exclude cancelled invoices and non-positive lines from sales mining.
    df=df[~df.invoice_id.str.upper().str.startswith('C')].copy()
    df['invoice_date']=pd.to_datetime(df.invoice_date,errors='coerce')
    for c in ['quantity','unit_price']: df[c]=pd.to_numeric(df[c],errors='coerce')
    df=df.dropna(subset=['invoice_id','invoice_date','customer_id','store_id','product_id','quantity','unit_price'])
    df=df[(df.quantity>0)&(df.unit_price>0)].copy()
    df['customer_id']=df.customer_id.astype('Int64').astype(str)
    df['product_id']=df.product_id.astype(str).str.strip()
    df['store_id']=df.store_id.astype(str).str.strip()
    df['product_name']=df.product_name.fillna(df.product_id).astype(str).str.strip()
    # Calculate each source row's revenue before aggregation. The source can
    # contain repeated lines for the same product in one invoice with different
    # timestamps and/or prices. The warehouse fact grain is one row per
    # invoice-product pair, so aggregate on exactly those business keys.
    df['line_revenue']=(df['quantity']*df['unit_price']).round(2)
    df=df.groupby(['invoice_id','product_id'],as_index=False,sort=False).agg(
        invoice_date=('invoice_date','min'),
        customer_id=('customer_id','first'),
        store_id=('store_id','first'),
        product_name=('product_name','first'),
        category=('category','first'),
        quantity=('quantity','sum'),
        line_revenue=('line_revenue','sum')
    )
    df['invoice_date']=pd.to_datetime(df.invoice_date).dt.date
    df['quantity']=df.quantity.astype(int)
    # Weighted unit price preserves the total revenue after combining lines.
    df['unit_price']=(df['line_revenue']/df['quantity']).round(4)
    df['line_revenue']=df['line_revenue'].round(2)
    return df

def load(df):
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        # Full refresh for reproducible coursework runs.
        s.execute(delete(FactSales)); s.execute(delete(DimDate)); s.execute(delete(DimProduct)); s.execute(delete(DimCustomer)); s.execute(delete(DimStore)); s.commit()
        dates=sorted(df.invoice_date.unique())
        s.add_all([DimDate(date_key=int(d.strftime('%Y%m%d')),full_date=d,day=d.day,month=d.month,month_name=d.strftime('%B'),quarter=(d.month-1)//3+1,year=d.year) for d in dates])
        for pid,g in df.groupby('product_id'):
            s.add(DimProduct(product_id=str(pid),product_name=str(g.iloc[0].product_name)[:160],category=str(g.iloc[0].category)[:100],unit_price=float(g.unit_price.median())))
        s.add_all([DimCustomer(customer_id=str(cid)) for cid in df.customer_id.unique()])
        # Source has country, not store; country is used as the geographic reporting dimension.
        s.add_all([DimStore(store_id=str(v),store_name=str(v)[:160]) for v in df.store_id.unique()])
        s.commit()
        pmap={x.product_id:x.product_key for x in s.scalars(select(DimProduct)).all()}; cmap={x.customer_id:x.customer_key for x in s.scalars(select(DimCustomer)).all()}; smap={x.store_id:x.store_key for x in s.scalars(select(DimStore)).all()}
        rows=[]
        for r in df.itertuples(index=False):
            rows.append(FactSales(invoice_id=str(r.invoice_id),date_key=int(r.invoice_date.strftime('%Y%m%d')),product_key=pmap[str(r.product_id)],customer_key=cmap[str(r.customer_id)],store_key=smap[str(r.store_id)],quantity=int(r.quantity),unit_price=float(r.unit_price),revenue=float(r.line_revenue)))
        s.add_all(rows); s.commit()
        return {'loaded_rows':len(df),'dates':len(dates),'products':len(pmap),'customers':len(cmap),'countries':len(smap)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--input',default='data/Online Retail.xlsx'); a=ap.parse_args()
    df=prepare(a.input)
    print('Preparation summary:',{'rows_after_cleaning':len(df),'customers':df.customer_id.nunique(),'products':df.product_id.nunique(),'countries':df.store_id.nunique(),'revenue':round(float(df.line_revenue.sum()),2)})
    print('Load result:',load(df))
