#!/usr/bin/env python
# coding: utf-8

# In[30]:


import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np


# In[147]:


df_paper_bureaucracy =   pd.read_excel(r'G:\Meu Drive\Doutorado\Artigos Finais\Artigo Best of 2 worlds\Best of two worlds DTA final.xlsx')


# In[148]:


df_paper_bureaucracy


# In[149]:


print(df_paper_bureaucracy.columns)


# In[218]:


# Ordena e calcula variação ano a ano
df = df_paper_bureaucracy.sort_values(['IBGE7', 'Year']).copy()
df['Year'] = pd.to_numeric(df['Year'], errors='coerce')

df['CareerEmployeeDiff'] = df.groupby('IBGE7')['CareerEmployeeabs'].diff()
df['PatronageDiff'] = df.groupby('IBGE7')['Patronageabs'].diff()

# Média anual das variações
df_avg = df.groupby('Year')[['CareerEmployeeDiff', 'PatronageDiff']].mean().reset_index()
df_avg.fillna(0, inplace=True)

# Anos de destaque
election_years = [2016, 2020]
pre_election_years = [2015, 2019]
first_years = [2017, 2021]

# Inicia o gráfico
fig, ax = plt.subplots(figsize=(10, 6))

# Faixas coloridas
for year in pre_election_years:
    ax.axvspan(year - 0.5, year + 0.5, color='blue', alpha=0.1, label='Pre-Election' if year == 2015 else "")
for year in election_years:
    ax.axvspan(year - 0.5, year + 0.5, color='red', alpha=0.1, label='Election Year' if year == 2016 else "")
for year in first_years:
    ax.axvspan(year - 0.5, year + 0.5, color='green', alpha=0.1, label='First Year' if year == 2017 else "")

# Linhas de variação médias
ax.plot(df_avg['Year'].values, df_avg['CareerEmployeeDiff'].values,
        marker='o', linestyle='-', color='orange', label='Δ Career Employee')
ax.plot(df_avg['Year'].values, df_avg['PatronageDiff'].values,
        marker='s', linestyle='--', color='orangered', label='Δ Patronage')

# Linha de base
ax.axhline(0, color='black', linestyle='--', linewidth=1)

# Títulos e rótulos
ax.set_title("Year-over-Year Difference: Career Employees vs. Patronage")
ax.set_xlabel("Year")
ax.set_ylabel("Year-over-Year Change")
ax.set_xlim(2015, 2021)


# Ajuste manual da escala do eixo Y
max_val = max(df_avg['CareerEmployeeDiff'].max(), df_avg['PatronageDiff'].max())
min_val = min(df_avg['CareerEmployeeDiff'].min(), df_avg['PatronageDiff'].min())
margin = 0.2 * max(abs(max_val), abs(min_val))
ax.set_ylim(-100, 100)

# Legenda central abaixo
ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.25), ncol=5)

plt.tight_layout()
plt.show()


# In[ ]:




