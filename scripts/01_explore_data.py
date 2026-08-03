from pathlib import Path
import pandas as pd

base_dir = Path(__file__).resolve().parent.parent
clientes_path = base_dir / 'data' / 'clientes.csv'
produtos_path = base_dir / 'data' / 'produtos_contratados.csv'

clientes = pd.read_csv(clientes_path)
produtos = pd.read_csv(produtos_path)

print('Clientes:', clientes.shape)
print('Produtos:', produtos.shape)
print('\nColunas clientes:', clientes.columns.tolist())
print('Colunas produtos:', produtos.columns.tolist())
print('\nResumo clientes:')
print(clientes.head())
print('\nResumo produtos:')
print(produtos.head())
