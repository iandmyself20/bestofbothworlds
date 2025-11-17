#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
import numpy as np
import unicodedata 
import difflib
import unidecode
from fuzzywuzzy import process


# In[28]:


from functools import reduce


# In[74]:


pip install rapidfuzz


# In[62]:


def remove_special_and_accented_characters(df):
    cleaned_df = df.copy()
    for col in cleaned_df.columns:
        if cleaned_df[col].dtype == 'O':  # 'O' represents object data type (strings)
            cleaned_df[col] = cleaned_df[col].apply(lambda x: ''.join(char for char in unicodedata.normalize('NFKD', str(x)) if unicodedata.category(char) != 'Mn'))
    return cleaned_df


# In[61]:


#correcting municipalities´names in STE databases
def correct_value(value, reference_column_values):
    closest_match = difflib.get_close_matches(value, reference_column_values, n=1)
    if closest_match:
        return closest_match[0]
    else:
        return value


# In[34]:


def normalize_text(text):
    if isinstance(text, str):
        return unidecode.unidecode(text).upper().strip()
    return text


# # IBGE database

# In[59]:


IBGEbase = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\dadosibge.csv',  engine = 'python',  delimiter=";", index_col=False, encoding='latin1')


# In[63]:


IBGE = remove_special_and_accented_characters(IBGEbase)


# In[64]:


IBGE['MUNICIPIO2'] = IBGE['MUNICIPIO2'].astype(object)
IBGE['MUNICIPIO'] = IBGE['MUNICIPIO'].astype(object)
IBGE['UF'] = IBGE['UF'].astype(object)


# In[65]:


IBGE = IBGE.reset_index(drop=True)


# In[66]:


mapping_dict = IBGE.set_index(['UF', 'MUNICIPIO2'])['IBGE7'].to_dict()


# In[67]:


IBGE


# # EXPLANATORY VARIABLE - Pork Barrel Funding

# 
# 
# pork barrel funding = legislative budget amendments - all amendments - values paid to municipalities. emenda = valor pago para órgão municipal para todas as emendas por beneficiado Source: SIGA / Câmara dos Deputados Fonte: https://www9qs.senado.leg.br/extensions/Siga_Brasil_Emendas/Siga_Brasil_Emendas.html
# 
# indicacao = informações e valores das emendas Fonte: Source / MGI https://www1.siop.planejamento.gov.br/QvAJAXZfc/opendoc.htm?document=IAS%2FExecucao_Orcamentaria.qvw&host=QVS%40pqlk04&anonymous=true&sheet=SH06

# In[11]:


pork = pd.read_excel(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\Sigabenefpagt290824.xlsx', engine='openpyxl')


# In[12]:


#criar colunar para o nome do municipio e UF
pork[['MUNICIPIO', 'UF']] = pork['Favorecido do Pagamento - Município/UF'].str.extract(r'-(?P<MUNICIPIO>[^-]+)-(?P<UF>[A-Z]{2})$')


# In[13]:


#retirar acentos de todo o df
pork = remove_special_and_accented_characters(pork)


# In[14]:


#separar o número da emenda do ano
pork[['Emenda', 'Ano']] = pork['Emenda (Número/Ano)'].str.split('-', expand=True)


# In[15]:


# Renomear a coluna de pagamento
pork = pork.rename(columns={'Pago + RP (Favorecido lista OB)': 'pago'})

# Converter a coluna 'pago' em inteiro
pork['pago'] = pd.to_numeric(pork['pago'], errors='coerce').fillna(0).astype(int)


# In[16]:


# Criar uma coluna para identificar com as emendas destinadas a municípios
pork['EmendaMun'] = (pork['Favorecido do Pagamento (Natureza Subgrupo)'] == 'ORGAO PUBLICO MUNICIPAL').astype(int)


# In[17]:


Siop = pd.read_excel(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\SIOP 290824.xlsx', index_col=False)


# In[18]:


#retirar acentos de todo o df
Siop = remove_special_and_accented_characters(Siop)


# In[19]:


#formatar colunas
Siop = Siop.rename(columns={'Empenhado': 'EmpenhadoSiop'})
Siop = Siop.rename(columns={'Pago': 'PagoSiop'})
Siop = Siop.rename(columns={'Nro. Emenda': 'Emenda'})
Siop['Ano'] = Siop['Ano'].astype(str)
Siop['Emenda'] = Siop['Emenda'].astype(str)


# In[20]:


Siop


# In[21]:


# juntar emendas e Siop, informando para cada pagamento por município o partido 
# Formatar a coluna Emenda em ambos os DataFrames
pork['Emenda'] = pork['Emenda'].astype(str).str.strip()
Siop['Emenda'] = Siop['Emenda'].astype(str).str.strip()

# Selecionar as colunas desejadas de cada DataFrame
pork_selected = pork[['MUNICIPIO', 'UF', 'Ano', 'pago',  'Emenda','EmendaMun']]
Siop_selected = Siop[['Partido','Emenda']]

# Realizar o merge mantendo emenda como referência
Siop_selected = Siop_selected.drop_duplicates(subset=['Emenda'])
dfpork = pd.merge(pork_selected, Siop_selected, on='Emenda', how='left')


# In[22]:


#criar coluna informando o valor pago para emendas destinadas a municípios
dfpork['pagoMun'] = dfpork.apply(lambda row: row['pago'] if row['EmendaMun'] == 1 else 0, axis=1)


# In[23]:


dfpork


# In[24]:


dfpork['MUNICIPIO'] = dfpork['MUNICIPIO'].astype(str).str.strip().str.upper()


# In[25]:


# Lista de DataFrames a serem corrigidos
dataframes = [
    dfpork
]

# Dicionário de substituições
substituicoes = {
    "OLHO D AGUA DAS FLORES": "OLHO D'AGUA DAS FLORES",
    "OLHO D AGUA DO CASADO": "OLHO D'AGUA DO CASADO",
    "OLHO D AGUA GRANDE": "OLHO D'AGUA GRANDE",
    "TANQUE D ARCA": "TANQUE D'ARCA",
    "DIAS D AVILA": "DIAS D'AVILA",
    "QUINJINGUE": "QUIJINGUE",
    "XIQUE-XIQUE": "XIQUEXIQUE",
    "ITAPAGE": "ITAPAJE",
    "SAO JOAO D ALIANCA": "SAO JOAO DA ALIANCA",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "APICUM-ACU": "APICUMACU",
    "CONCEICAO DO LAGO-ACU": "CONCEICAO DO LAGOACU",
    "OLHO D AGUA DAS CUNHAS": "OLHO D'AGUA DAS CUNHAS",
    "PINDARE-MIRIM": "PINDAREMIRIM",
    "DONA EUSEBIA": "DONA EUZEBIA",
    "GUARDA-MOR": "GUARDAMOR",
    "OLHOS D AGUA": "OLHOS D'AGUA",
    "PINGO D AGUA": "PINGO D'AGUA",
    "SAPUCAI-MIRIM": "SAPUCAIMIRIM",
    "SEM PEIXE": "SEMPEIXE",
    "SAO THOME DAS LETRAS": "SAO TOME DAS LETRAS",
    "CONQUISTA D OESTE": "CONQUISTA DO OESTE",
    "FIGUEIROPOLIS D OESTE": "FIGUEIROPOLIS D'OESTE",
    "GLORIA D OESTE": "GLORIA D'OESTE",
    "LAMBARI D OESTE": "LAMBARI D'OESTE",
    "MIRASSOL D OESTE": "MIRASSOL D'OESTE",
    "ELDORADO DOS CARAJAS": "ELDORADO DOS CARAJAS",
    "IGARAPE-ACU": "IGARAPEACU",
    "IGARAPE-MIRI": "IGARAPEMIRI",
    "PAU D ARCO": "PAU D'ARCO",
    "PEIXE-BOI": "PEIXEBOI",
    "SANTA ISABEL DO PARA": "SANTA ISABEL DO PARA",
    "TOME-ACU": "TOMEACU",
    "MAE D AGUA": "MAE D'AGUA",
    "OLHO D AGUA": "OLHO D'AGUA",
    "SAO DOMINGOS DE POMBAL": "SAO DOMINGOS",
    "BELEM DE SAO FRANCISCO": "BELEM DO SAO FRANCISCO",
    "IGUARACI": "IGUARACY",
    "BARRA D ALCANTARA": "BARRA D'ALCANTARA",
    "OLHO D AGUA DO PIAUI": "OLHO D'AGUA DO PIAUI",
    "PAU D ARCO DO PIAUI": "PAU DARCO DO PIAUI",
    "DIAMANTE D OESTE": "DIAMANTE DO OESTE",
    "ITAPEJARA D OESTE": "ITAPEJARA D'OESTE",
    "PEROLA D OESTE": "PEROLA D'OESTE",
    "RANCHO ALEGRE D OESTE": "RANCHO ALEGRE DO OESTE",
    "SAO JORGE D OESTE": "SAO JORGE DO OESTE",
    "TRAJANO DE MORAIS": "TRAJANO DE MORAES",
    "VARRE-SAI": "VARRESAI",
    "ASSU": "ACU",
    "BOA SAUDE": "BOA SAUDE",
    "CEARA-MIRIM": "CEARAMIRIM",
    "GOVERNADOR DIX-SEPT ROSADO": "GOVERNADOR DIXSEPT ROSADO",
    "LAGOA D ANTA": "LAGOA D'ANTA",
    "OLHO D AGUA DO BORGES": "OLHO D'AGUA DO BORGES",
    "VENHA-VER": "VENHAVER",
    "JI-PARANA": "JIPARANA",
    "NOVA BRASILANDIA DO OESTE": "NOVA BRASILANDIA DOESTE",
    "SANTA LUZIA DO OESTE": "SANTA LUZIA D'OESTE",
    "ENTRE-IJUIS": "ENTREIJUIS",
    "NAO-ME-TOQUE": "NAOMETOQUE",
    "XANGRI-LA": "XANGRILA",
    "GRAO-PARA": "GRAOPARA",
    "HERVAL D OESTE": "HERVAL D'OESTE",
    "LUIS ALVES": "LUIS ALVES",
    "AMPARO DE SAO FRANCISCO": "AMPARO DO SAO FRANCISCO",
    "GRACCHO CARDOSO": "GRACHO CARDOSO",
    "ITAPORANGA D AJUDA": "ITAPORANGA DA AJUDA",
    "ESPIGAO D OESTE": "ESPIGAO DO OESTE",
    "SANTA BARBARA DOESTE": "SANTA BARBARA DOESTE",
    "SANTA CLARA D OESTE": "SANTA CLARA D'OESTE",
    "SANTA RITA D OESTE": "SANTA RITA DO OESTE",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "BRASILIA": "BRASILIA",
    "OLHOS D'AGUA": "OLHOSD'AGUA",
    "PINGO D'AGUA": "PINGODAGUA",
    "GLORIA D'OESTE": "GLORIA DO OESTE",
    "ELDORADO DOS CARAJAS":"ELDORADO DO CARAJAS",
    "PAU D'ARCO":"PAU DARCO",
    "SANTA ISABEL DO PARA":"SANTA ISABEL",
    "MAE D'AGUA":"MAE DAGUA",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE", 
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D'OESTE",
    "BOA SAUDE":"JANUARIO CICCO",
    "LUIS ALVES":"LUIZ ALVES",
    "APARECIDA D OESTE":"APARECIDA D'OESTE", 
    "ARCO-IRIS": "ARCOIRIS", 
    "EMBU-GUACU":"EMBUGUACU",
    "ESTRELA D OESTE":"ESTRELA DO OESTE",
    "GUARANI D OESTE":"GUARANI D'OESTE", 
    "PALMEIRA D OESTE":"PALMEIRA D'OESTE",
    "PARIQUERA-ACU": "PARIQUERAACU",
    "SANTA BARBARA D OESTE":"SANTA BARBARA DO OESTE",
    "SAO JOAO DO PAU D ALHO":"SAO JOAO DO PAU D'ALHO",
    "SAO LUIS DO PARAITINGA":"SAO LUIZ DO PARAITINGA", 
    "COUTO DE MAGALHAES":"COUTO MAGALHAES", 
    "FORTALEZA DO TABOCAO":"FORTALEZA",
    "SAO VALERIO DA NATIVIDADE":"SAO VALERIO",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE",
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D´OESTE",
    "ESTRELA DO OESTE":"ESTRELA",
    "SAO JOAO D'ALIANCA":"SAO JOAO DA ALIANCA",
    "CONQUISTA D'OESTE":"CONQUISTA DO OESTE", 
    "PAU D'ARCO DO PIAUI":"PAU DARCO DO PIAUI",
    "DIAMANTE D'OESTE": "DIAMANTE DO OESTE",
    "ITAPORANGA D'AJUDA":"ITAPORANGA DA AJUDA",
    "ESTRELA D'OESTE":"ESTRELA",
    "SANTA BARBARA D'OESTE":"SANTA BARBARA",
    "SANTA RITA D'OESTE":"SANTA RITA",
    "ALTA FLORESTA D'OESTE": "ALTA FLORESTA DO OESTE",
    "MANAUS":"MANAUS",
    "AUGUSTO SEVERO":"SAO GONCALO DO AMARANTE",
    "IJUIS":"ENTREIJUIS",
    "ADUSTINA":"ADUSTINA",
    "XIQUE":"XIQUEXIQUE",
    "GUAJARAMIM":"GUAJARAMIRIM"
}

# Aplicar as substituições em todos os DataFrames
for df in dataframes:
    df['MUNICIPIO'] = df['MUNICIPIO'].replace(substituicoes)


# In[26]:


# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA"
}

# Criar chave única para dfpork e IBGE
dfpork['CHAVE_UF_MUNICIPIO'] = dfpork.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
dfpork['CHAVE_UF_MUNICIPIO'] = dfpork['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
dfpork = dfpork.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = dfpork[dfpork['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
dfpork = dfpork[dfpork['CHAVE_UF_MUNICIPIO'].notna() & (dfpork['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")



# In[27]:


dfpork


# # Municipal public administration employees - political engagement

# This variable measures the proportion of political engagement of local level public administration career employees. It is measured as the percentage of municipal government career employees by other candidates at a given municipality. For mayor and town hall elections.
# 
# Source: Superior Electoral Court - TSE. https://dadosabertos.tse.jus.br/dataset/candidatos-2020-subtemas

# In[28]:


Candidates2012 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\consulta_cand_2012_BRASIL.csv', engine='python', delimiter=";", index_col=False, encoding="latin1" )


# In[29]:


Candidates2012


# In[30]:


Candidates2016 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\consulta_cand_2016_BRASIL.csv', engine='python', delimiter=";", index_col=False, encoding="latin1" )


# In[31]:


Candidates2020 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\consulta_cand_2020_BRASIL.csv', engine='python', delimiter=";", index_col=False, encoding="latin1" )


# In[32]:


Candidates2012 = remove_special_and_accented_characters(Candidates2012)
Candidates2016 = remove_special_and_accented_characters(Candidates2016)
Candidates2020 = remove_special_and_accented_characters(Candidates2020)


# In[33]:


#creating the variable "CareerPolParticipation" for election 2012

Candidates2012_grouped = Candidates2012.groupby(['SG_UF', 'NM_UE'])['CD_OCUPACAO'].agg(
    careeremployee=lambda x: (x == 298).sum(),
    others=lambda x: (x != 298).sum()
).reset_index()


Candidates2012_grouped['CareerPolParticipation2012'] = (Candidates2012_grouped['careeremployee'] /  Candidates2012_grouped['others']) 


# In[34]:


Candidates2012_grouped = Candidates2012_grouped.rename(columns={
    'careeremployee': 'CareerEmployeePolPart2012',
    'others': 'OthersPolPart2012'
})

Candidates2012_grouped = Candidates2012_grouped.rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[35]:


Candidates2012_grouped


# In[36]:


#creating the variable "CareerPolParticipation" for election 2016

Candidates2016_grouped = Candidates2016.groupby(['SG_UF', 'NM_UE'])['CD_OCUPACAO'].agg(
    careeremployee=lambda x: (x == 298).sum(),
    others=lambda x: (x != 298).sum()
).reset_index()


Candidates2016_grouped['CareerPolParticipation2016'] = Candidates2016_grouped['careeremployee'] /  Candidates2016_grouped['others']


# In[37]:


Candidates2016_grouped


# In[38]:


Candidates2016_grouped = Candidates2016_grouped.rename(columns={
    'careeremployee': 'CareerEmployeePolPart2016',
    'others': 'OthersPolPart2016'
})



Candidates2016_grouped = Candidates2016_grouped.rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[39]:


#creating the variable "CareerPolParticipation" for election 2020

Candidates2020_grouped = Candidates2020.groupby(['SG_UF', 'NM_UE'])['CD_OCUPACAO'].agg(
    careeremployee=lambda x: (x == 298).sum(),
    others=lambda x: (x != 298).sum()
).reset_index()


Candidates2020_grouped['CareerPolParticipation2020'] = Candidates2020_grouped['careeremployee'] /  Candidates2020_grouped['others']


# In[40]:


Candidates2020_grouped = Candidates2020_grouped.rename(columns={
    'careeremployee': 'CareerEmployeePolPart2020',
    'others': 'OthersPolPart2020'
})


Candidates2020_grouped = Candidates2020_grouped.rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[41]:


# Lista de DataFrames a serem corrigidos
dataframes = [
    Candidates2012_grouped, Candidates2016_grouped, Candidates2020_grouped
]

# Dicionário de substituições
substituicoes = {
    "OLHO D AGUA DAS FLORES": "OLHO D'AGUA DAS FLORES",
    "OLHO D AGUA DO CASADO": "OLHO D'AGUA DO CASADO",
    "OLHO D AGUA GRANDE": "OLHO D'AGUA GRANDE",
    "TANQUE D ARCA": "TANQUE D'ARCA",
    "DIAS D AVILA": "DIAS D'AVILA",
    "QUINJINGUE": "QUIJINGUE",
    "XIQUE-XIQUE": "XIQUEXIQUE",
    "ITAPAGE": "ITAPAJE",
    "SAO JOAO D ALIANCA": "SAO JOAO DA ALIANCA",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "APICUM-ACU": "APICUMACU",
    "CONCEICAO DO LAGO-ACU": "CONCEICAO DO LAGOACU",
    "OLHO D AGUA DAS CUNHAS": "OLHO D'AGUA DAS CUNHAS",
    "PINDARE-MIRIM": "PINDAREMIRIM",
    "DONA EUSEBIA": "DONA EUZEBIA",
    "GUARDA-MOR": "GUARDAMOR",
    "OLHOS D AGUA": "OLHOS D'AGUA",
    "PINGO D AGUA": "PINGO D'AGUA",
    "SAPUCAI-MIRIM": "SAPUCAIMIRIM",
    "SEM PEIXE": "SEMPEIXE",
    "SAO THOME DAS LETRAS": "SAO TOME DAS LETRAS",
    "CONQUISTA D OESTE": "CONQUISTA DO OESTE",
    "FIGUEIROPOLIS D OESTE": "FIGUEIROPOLIS D'OESTE",
    "GLORIA D OESTE": "GLORIA D'OESTE",
    "LAMBARI D OESTE": "LAMBARI D'OESTE",
    "MIRASSOL D OESTE": "MIRASSOL D'OESTE",
    "ELDORADO DOS CARAJAS": "ELDORADO DOS CARAJAS",
    "IGARAPE-ACU": "IGARAPEACU",
    "IGARAPE-MIRI": "IGARAPEMIRI",
    "PAU D ARCO": "PAU D'ARCO",
    "PEIXE-BOI": "PEIXEBOI",
    "SANTA ISABEL DO PARA": "SANTA ISABEL DO PARA",
    "TOME-ACU": "TOMEACU",
    "MAE D AGUA": "MAE D'AGUA",
    "OLHO D AGUA": "OLHO D'AGUA",
    "SAO DOMINGOS DE POMBAL": "SAO DOMINGOS",
    "BELEM DE SAO FRANCISCO": "BELEM DO SAO FRANCISCO",
    "IGUARACI": "IGUARACY",
    "BARRA D ALCANTARA": "BARRA D'ALCANTARA",
    "OLHO D AGUA DO PIAUI": "OLHO D'AGUA DO PIAUI",
    "PAU D ARCO DO PIAUI": "PAU DARCO DO PIAUI",
    "DIAMANTE D OESTE": "DIAMANTE DO OESTE",
    "ITAPEJARA D OESTE": "ITAPEJARA D'OESTE",
    "PEROLA D OESTE": "PEROLA D'OESTE",
    "RANCHO ALEGRE D OESTE": "RANCHO ALEGRE DO OESTE",
    "SAO JORGE D OESTE": "SAO JORGE DO OESTE",
    "TRAJANO DE MORAIS": "TRAJANO DE MORAES",
    "VARRE-SAI": "VARRESAI",
    "ASSU": "ACU",
    "BOA SAUDE": "BOA SAUDE",
    "CEARA-MIRIM": "CEARAMIRIM",
    "GOVERNADOR DIX-SEPT ROSADO": "GOVERNADOR DIXSEPT ROSADO",
    "LAGOA D ANTA": "LAGOA D'ANTA",
    "OLHO D AGUA DO BORGES": "OLHO D'AGUA DO BORGES",
    "VENHA-VER": "VENHAVER",
    "JI-PARANA": "JIPARANA",
    "NOVA BRASILANDIA DO OESTE": "NOVA BRASILANDIA DOESTE",
    "SANTA LUZIA DO OESTE": "SANTA LUZIA D'OESTE",
    "ENTRE-IJUIS": "ENTREIJUIS",
    "NAO-ME-TOQUE": "NAOMETOQUE",
    "XANGRI-LA": "XANGRILA",
    "GRAO-PARA": "GRAOPARA",
    "HERVAL D OESTE": "HERVAL D'OESTE",
    "LUIS ALVES": "LUIS ALVES",
    "AMPARO DE SAO FRANCISCO": "AMPARO DO SAO FRANCISCO",
    "GRACCHO CARDOSO": "GRACHO CARDOSO",
    "ITAPORANGA D AJUDA": "ITAPORANGA DA AJUDA",
    "ESPIGAO D OESTE": "ESPIGAO DO OESTE",
    "SANTA BARBARA DOESTE": "SANTA BARBARA DOESTE",
    "SANTA CLARA D OESTE": "SANTA CLARA D'OESTE",
    "SANTA RITA D OESTE": "SANTA RITA DO OESTE",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "BRASILIA": "BRASILIA",
    "OLHOS D'AGUA": "OLHOSD'AGUA",
    "PINGO D'AGUA": "PINGODAGUA",
    "GLORIA D'OESTE": "GLORIA DO OESTE",
    "ELDORADO DOS CARAJAS":"ELDORADO DO CARAJAS",
    "PAU D'ARCO":"PAU DARCO",
    "SANTA ISABEL DO PARA":"SANTA ISABEL",
    "MAE D'AGUA":"MAE DAGUA",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE", 
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D'OESTE",
    "BOA SAUDE":"JANUARIO CICCO",
    "LUIS ALVES":"LUIZ ALVES",
    "APARECIDA D OESTE":"APARECIDA D'OESTE", 
    "ARCO-IRIS": "ARCOIRIS", 
    "EMBU-GUACU":"EMBUGUACU",
    "ESTRELA D OESTE":"ESTRELA DO OESTE",
    "GUARANI D OESTE":"GUARANI D'OESTE", 
    "PALMEIRA D OESTE":"PALMEIRA D'OESTE",
    "PARIQUERA-ACU": "PARIQUERAACU",
    "SANTA BARBARA D OESTE":"SANTA BARBARA DO OESTE",
    "SAO JOAO DO PAU D ALHO":"SAO JOAO DO PAU D'ALHO",
    "SAO LUIS DO PARAITINGA":"SAO LUIZ DO PARAITINGA", 
    "COUTO DE MAGALHAES":"COUTO MAGALHAES", 
    "FORTALEZA DO TABOCAO":"TABOCAO",
    "SAO VALERIO DA NATIVIDADE":"SAO VALERIO",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE",
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D´OESTE",
    "ESTRELA DO OESTE":"ESTRELA",
    "SAO JOAO D'ALIANCA":"SAO JOAO DA ALIANCA",
    "CONQUISTA D'OESTE":"CONQUISTA DO OESTE", 
    "PAU D'ARCO DO PIAUI":"PAU DARCO DO PIAUI",
    "DIAMANTE D'OESTE": "DIAMANTE DO OESTE",
    "ITAPORANGA D'AJUDA":"ITAPORANGA DA AJUDA",
    "ESTRELA D'OESTE":"ESTRELA",
    "SANTA BARBARA D'OESTE":"SANTA BARBARA",
    "SANTA RITA D'OESTE":"SANTA RITA",
    "ALTA FLORESTA D'OESTE": "ALTA FLORESTA DO OESTE",
    "MANAUS":"MANAUS",
    "AUGUSTO SEVERO":"SAO GONCALO DO AMARANTE",
    "IJUIS":"ENTREIJUIS",
    "ADUSTINA":"ADUSTINA",
    "XIQUE":"XIQUEXIQUE",
    "GUAJARAMIM":"GUAJARAMIRIM"
}

# Aplicar as substituições em todos os DataFrames
for df in dataframes:
    df['MUNICIPIO'] = df['MUNICIPIO'].replace(substituicoes)


# In[42]:


#Including IBGECode - Candidates2012

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
     "TO_FORTALEZA":" TO_TABOCAO"
}

# Criar chave única para dfpork e IBGE
Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2012_grouped.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2012_grouped['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
Candidates2012_grouped = Candidates2012_grouped.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = Candidates2012_grouped[Candidates2012_grouped['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
Candidates2012_grouped = Candidates2012_grouped[Candidates2012_grouped['CHAVE_UF_MUNICIPIO'].notna() & (Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[43]:


#Including IBGECode - Candidates2016

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
     "TO_FORTALEZA":" TO_TABOCAO"
}

# Criar chave única para dfpork e IBGE
Candidates2016_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2016_grouped.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
Candidates2016_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2016_grouped['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
Candidates2016_grouped = Candidates2016_grouped.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = Candidates2012_grouped[Candidates2012_grouped['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
Candidates2016_grouped = Candidates2016_grouped[Candidates2016_grouped['CHAVE_UF_MUNICIPIO'].notna() & (Candidates2016_grouped['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[44]:


#Including IBGECode - Candidates2016

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
     "TO_FORTALEZA":" TO_TABOCAO"
}

# Criar chave única para dfpork e IBGE
Candidates2020_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2020_grouped.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
Candidates2020_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2020_grouped['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
Candidates2020_grouped = Candidates2020_grouped.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = Candidates2020_grouped[Candidates2012_grouped['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
Candidates2020_grouped = Candidates2020_grouped[Candidates2020_grouped['CHAVE_UF_MUNICIPIO'].notna() & (Candidates2020_grouped['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[45]:


#Including IBGECode - Candidates2020

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
     "TO_FORTALEZA":" TO_TABOCAO"
}

# Criar chave única para dfpork e IBGE
Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2012_grouped.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] = Candidates2012_grouped['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
Candidates2012_grouped = Candidates2012_grouped.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE7']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = Candidates2012_grouped[Candidates2012_grouped['IBGE7'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
Candidates2012_grouped = Candidates2012_grouped[Candidates2012_grouped['CHAVE_UF_MUNICIPIO'].notna() & (Candidates2012_grouped['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[46]:


# Creating variables "MayorReelected2012" and "MayorParty2012"

MayorElection2012 = Candidates2012[
    (Candidates2012['DS_CARGO'] == 'PREFEITO') & 
    (Candidates2012['DS_SIT_TOT_TURNO'] == 'ELEITO')
][['SG_UF', 'NM_UE', 'ST_REELEICAO', 'SG_PARTIDO']]

# Renaming columns
MayorElection2012 = MayorElection2012.rename(columns={
    'ST_REELEICAO': 'Reelected2012',
    'SG_PARTIDO': 'MayorParty2012',
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})

 


# In[47]:


# Creating variables "MayorReelected2016" and "MayorParty2016"


MayorElection2016 = Candidates2016[
    (Candidates2016['DS_CARGO'] == 'PREFEITO') & 
    (Candidates2016['DS_SIT_TOT_TURNO'] == 'ELEITO')
][['SG_UF', 'NM_UE', 'ST_REELEICAO', 'SG_PARTIDO']]

# Renaming columns
MayorElection2016 = MayorElection2016.rename(columns={
    'ST_REELEICAO': 'Reelected2016',
    'SG_PARTIDO': 'MayorParty2016',
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})

MayorElection2016['MUNICIPIO'] = MayorElection2016['MUNICIPIO'].replace("ALTA FLORESTA D'OESTE", "ALTA FLORESTA DO OESTE")


# In[48]:


# Creating variables "MayorReelected2020" and "MayorParty2020

MayorElection2020 = Candidates2020[
    (Candidates2020['DS_CARGO'] == 'PREFEITO') & 
    (Candidates2020['DS_SIT_TOT_TURNO'] == 'ELEITO')
][['SG_UF', 'NM_UE', 'ST_REELEICAO', 'SG_PARTIDO']]

# Renaming columns
MayorElection2020 = MayorElection2020.rename(columns={
    'ST_REELEICAO': 'Reelected2020',
    'SG_PARTIDO': 'MayorParty2020',
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})

MayorElection2020['MUNICIPIO'] = MayorElection2020['MUNICIPIO'].replace("ALTA FLORESTA D'OESTE", "ALTA FLORESTA DO OESTE")


# In[49]:


# Lista de DataFrames a serem corrigidos
dataframes = [
    MayorElection2012, MayorElection2016, MayorElection2020
]

# Dicionário de substituições
substituicoes = {
    "OLHO D AGUA DAS FLORES": "OLHO D'AGUA DAS FLORES",
    "OLHO D AGUA DO CASADO": "OLHO D'AGUA DO CASADO",
    "OLHO D AGUA GRANDE": "OLHO D'AGUA GRANDE",
    "TANQUE D ARCA": "TANQUE D'ARCA",
    "DIAS D AVILA": "DIAS D'AVILA",
    "QUINJINGUE": "QUIJINGUE",
    "XIQUE-XIQUE": "XIQUEXIQUE",
    "ITAPAGE": "ITAPAJE",
    "SAO JOAO D ALIANCA": "SAO JOAO DA ALIANCA",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "APICUM-ACU": "APICUMACU",
    "CONCEICAO DO LAGO-ACU": "CONCEICAO DO LAGOACU",
    "OLHO D AGUA DAS CUNHAS": "OLHO D'AGUA DAS CUNHAS",
    "PINDARE-MIRIM": "PINDAREMIRIM",
    "DONA EUSEBIA": "DONA EUZEBIA",
    "GUARDA-MOR": "GUARDAMOR",
    "OLHOS D AGUA": "OLHOS D'AGUA",
    "PINGO D AGUA": "PINGO D'AGUA",
    "SAPUCAI-MIRIM": "SAPUCAIMIRIM",
    "SEM PEIXE": "SEMPEIXE",
    "SAO THOME DAS LETRAS": "SAO TOME DAS LETRAS",
    "CONQUISTA D OESTE": "CONQUISTA DO OESTE",
    "FIGUEIROPOLIS D OESTE": "FIGUEIROPOLIS D'OESTE",
    "GLORIA D OESTE": "GLORIA D'OESTE",
    "LAMBARI D OESTE": "LAMBARI D'OESTE",
    "MIRASSOL D OESTE": "MIRASSOL D'OESTE",
    "ELDORADO DOS CARAJAS": "ELDORADO DOS CARAJAS",
    "IGARAPE-ACU": "IGARAPEACU",
    "IGARAPE-MIRI": "IGARAPEMIRI",
    "PAU D ARCO": "PAU D'ARCO",
    "PEIXE-BOI": "PEIXEBOI",
    "SANTA ISABEL DO PARA": "SANTA ISABEL DO PARA",
    "TOME-ACU": "TOMEACU",
    "MAE D AGUA": "MAE D'AGUA",
    "OLHO D AGUA": "OLHO D'AGUA",
    "SAO DOMINGOS DE POMBAL": "SAO DOMINGOS",
    "BELEM DE SAO FRANCISCO": "BELEM DO SAO FRANCISCO",
    "IGUARACI": "IGUARACY",
    "BARRA D ALCANTARA": "BARRA D'ALCANTARA",
    "OLHO D AGUA DO PIAUI": "OLHO D'AGUA DO PIAUI",
    "PAU D ARCO DO PIAUI": "PAU DARCO DO PIAUI",
    "DIAMANTE D OESTE": "DIAMANTE DO OESTE",
    "ITAPEJARA D OESTE": "ITAPEJARA D'OESTE",
    "PEROLA D OESTE": "PEROLA D'OESTE",
    "RANCHO ALEGRE D OESTE": "RANCHO ALEGRE DO OESTE",
    "SAO JORGE D OESTE": "SAO JORGE DO OESTE",
    "TRAJANO DE MORAIS": "TRAJANO DE MORAES",
    "VARRE-SAI": "VARRESAI",
    "ASSU": "ACU",
    "BOA SAUDE": "BOA SAUDE",
    "CEARA-MIRIM": "CEARAMIRIM",
    "GOVERNADOR DIX-SEPT ROSADO": "GOVERNADOR DIXSEPT ROSADO",
    "LAGOA D ANTA": "LAGOA D'ANTA",
    "OLHO D AGUA DO BORGES": "OLHO D'AGUA DO BORGES",
    "VENHA-VER": "VENHAVER",
    "JI-PARANA": "JIPARANA",
    "NOVA BRASILANDIA DO OESTE": "NOVA BRASILANDIA DOESTE",
    "SANTA LUZIA DO OESTE": "SANTA LUZIA D'OESTE",
    "ENTRE-IJUIS": "ENTREIJUIS",
    "NAO-ME-TOQUE": "NAOMETOQUE",
    "XANGRI-LA": "XANGRILA",
    "GRAO-PARA": "GRAOPARA",
    "HERVAL D OESTE": "HERVAL D'OESTE",
    "LUIS ALVES": "LUIS ALVES",
    "AMPARO DE SAO FRANCISCO": "AMPARO DO SAO FRANCISCO",
    "GRACCHO CARDOSO": "GRACHO CARDOSO",
    "ITAPORANGA D AJUDA": "ITAPORANGA DA AJUDA",
    "ESPIGAO D OESTE": "ESPIGAO DO OESTE",
    "SANTA BARBARA DOESTE": "SANTA BARBARA DOESTE",
    "SANTA CLARA D OESTE": "SANTA CLARA D'OESTE",
    "SANTA RITA D OESTE": "SANTA RITA DO OESTE",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "BRASILIA": "BRASILIA",
    "OLHOS D'AGUA": "OLHOSD'AGUA",
    "PINGO D'AGUA": "PINGODAGUA",
    "GLORIA D'OESTE": "GLORIA DO OESTE",
    "ELDORADO DOS CARAJAS":"ELDORADO DO CARAJAS",
    "PAU D'ARCO":"PAU DARCO",
    "SANTA ISABEL DO PARA":"SANTA ISABEL",
    "MAE D'AGUA":"MAE DAGUA",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE", 
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D'OESTE",
    "BOA SAUDE":"JANUARIO CICCO",
    "LUIS ALVES":"LUIZ ALVES",
    "APARECIDA D OESTE":"APARECIDA D'OESTE", 
    "ARCO-IRIS": "ARCOIRIS", 
    "EMBU-GUACU":"EMBUGUACU",
    "ESTRELA D OESTE":"ESTRELA DO OESTE",
    "GUARANI D OESTE":"GUARANI D'OESTE", 
    "PALMEIRA D OESTE":"PALMEIRA D'OESTE",
    "PARIQUERA-ACU": "PARIQUERAACU",
    "SANTA BARBARA D OESTE":"SANTA BARBARA DO OESTE",
    "SAO JOAO DO PAU D ALHO":"SAO JOAO DO PAU D'ALHO",
    "SAO LUIS DO PARAITINGA":"SAO LUIZ DO PARAITINGA", 
    "COUTO DE MAGALHAES":"COUTO MAGALHAES", 
    "FORTALEZA DO TABOCAO":"TABOCAO",
    "SAO VALERIO DA NATIVIDADE":"SAO VALERIO",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE",
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D´OESTE",
    "ESTRELA DO OESTE":"ESTRELA",
    "SAO JOAO D'ALIANCA":"SAO JOAO DA ALIANCA",
    "CONQUISTA D'OESTE":"CONQUISTA DO OESTE", 
    "PAU D'ARCO DO PIAUI":"PAU DARCO DO PIAUI",
    "DIAMANTE D'OESTE": "DIAMANTE DO OESTE",
    "ITAPORANGA D'AJUDA":"ITAPORANGA DA AJUDA",
    "ESTRELA D'OESTE":"ESTRELA",
    "SANTA BARBARA D'OESTE":"SANTA BARBARA",
    "SANTA RITA D'OESTE":"SANTA RITA",
    "ALTA FLORESTA D'OESTE": "ALTA FLORESTA DO OESTE",
    "MANAUS":"MANAUS",
    "AUGUSTO SEVERO":"SAO GONCALO DO AMARANTE",
    "IJUIS":"ENTREIJUIS",
    "ADUSTINA":"ADUSTINA",
    "XIQUE":"XIQUEXIQUE",
    "GUAJARAMIM":"GUAJARAMIRIM"
}

# Aplicar as substituições em todos os DataFrames
for df in dataframes:
    df['MUNICIPIO'] = df['MUNICIPIO'].replace(substituicoes)


# In[50]:


#Including IBGECode - MayorElection2012

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
     "TO_FORTALEZA":" TO_TABOCAO"
}

# Criar chave única para dfpork e IBGE
MayorElection2012['CHAVE_UF_MUNICIPIO'] = MayorElection2012.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
MayorElection2012['CHAVE_UF_MUNICIPIO'] = MayorElection2012['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
MayorElection2012 = MayorElection2012.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = MayorElection2012[MayorElection2012['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
MayorElection2012 = MayorElection2012[Candidates2012_grouped['CHAVE_UF_MUNICIPIO'].notna() & (MayorElection2012['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[51]:


#Including IBGECode - MayorElection2016

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
    "TO_FORTALEZA":" TO_TABOCAO",
    "BA_CAMACA":"BA_CAMACAN",
    "RN_AREZ":"RN_ARES"
}

# Criar chave única para dfpork e IBGE
MayorElection2016['CHAVE_UF_MUNICIPIO'] = MayorElection2016.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
MayorElection2016['CHAVE_UF_MUNICIPIO'] = MayorElection2016['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
MayorElection2016 = MayorElection2016.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = MayorElection2016[MayorElection2016['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
MayorElection2016 = MayorElection2016[MayorElection2016['CHAVE_UF_MUNICIPIO'].notna() & (MayorElection2016['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[52]:


#Including IBGECode - MayorElection2020

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
    "TO_FORTALEZA":" TO_TABOCAO",
    "BA_CAMACA":" BA_CAMACAN",
    "RN_AREZ":"RN_ARES",
    "MA_SAOFELIXDEBALSAS": "MA_SAOFELIXDEBALSAS"
}

# Criar chave única para dfpork e IBGE
MayorElection2020['CHAVE_UF_MUNICIPIO'] = MayorElection2020.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
MayorElection2020['CHAVE_UF_MUNICIPIO'] = MayorElection2020['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
MayorElection2020 = MayorElection2020.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = MayorElection2020[MayorElection2016['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
MayorElection2020 = MayorElection2020[MayorElection2016['CHAVE_UF_MUNICIPIO'].notna() & (MayorElection2020['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[53]:


MayorElection2020  


# In[54]:


Reelection2012 = MayorElection2012.groupby('IBGE')['Reelected2012'].agg('first').reset_index()


# In[55]:


valores_unicos = Reelection2012['Reelected2012'].unique()

print(valores_unicos)


# In[56]:



# Dicionário com os valores a serem substituídos
mapeamento = {'S': '1', 'N': '0', 'Nao divulgavel': '0'}

# Substituir os valores da coluna 'Status'
Reelection2012['Reelected2012'] = Reelection2012['Reelected2012'].replace(mapeamento)

print(Reelection2012)


# In[57]:


Reelection2016 = MayorElection2016.groupby('IBGE')['Reelected2016'].agg('first').reset_index()


# In[58]:


valores_unicos = Reelection2016['Reelected2016'].unique()

print(valores_unicos)


# In[59]:


# Substituir os valores da coluna 'Status'
Reelection2016['Reelected2016'] = Reelection2016['Reelected2016'].replace(mapeamento)


# In[60]:


Reelection2020= MayorElection2020.groupby('IBGE')['Reelected2020'].agg('first').reset_index()
Reelection2020['Reelected2020'] = Reelection2020['Reelected2020'].replace(mapeamento)


# # PARTISANSHIP
# 
# This variable is defined the volume and number of amendments from deputies of the same partyas the mayor.

# In[61]:


def merge_mayor_party(dfpork, mayor_2012, mayor_2016, mayor_2020):
    """
    Merges the appropriate MayorElection dataset based on the year in dfpork.
    Ensures 'IBGE' is an integer before merging.
    Assigns 1 if the Mayor's Party matches the payment's 'Partido' column.
    Returns only the 'Ano' and 'Partisanship' columns.
    """
    # Garantir que 'Ano' seja numérico
    dfpork['Ano'] = pd.to_numeric(dfpork['Ano'], errors='coerce')

    # Garantir que 'IBGE' seja numérico e inteiro em todos os DataFrames antes do merge
    dfpork['IBGE'] = pd.to_numeric(dfpork['IBGE'], errors='coerce').astype('Int64')
    mayor_2012['IBGE'] = pd.to_numeric(mayor_2012['IBGE'], errors='coerce').astype('Int64')
    mayor_2016['IBGE'] = pd.to_numeric(mayor_2016['IBGE'], errors='coerce').astype('Int64')
    mayor_2020['IBGE'] = pd.to_numeric(mayor_2020['IBGE'], errors='coerce').astype('Int64')

    # Merge dfpork com os datasets de eleições municipais
    dfporkpartisan = dfpork.merge(mayor_2012, on='IBGE', how='left', suffixes=('', '_2012'))
    dfporkpartisan = dfporkpartisan.merge(mayor_2016, on='IBGE', how='left', suffixes=('', '_2016'))
    dfporkpartisan = dfporkpartisan.merge(mayor_2020, on='IBGE', how='left', suffixes=('', '_2020'))
 
    # Selecionar o partido correto do prefeito com base no ano
    dfporkpartisan['MayorParty'] = np.where(
        dfporkpartisan['Ano'].between(2015, 2016), dfporkpartisan['MayorParty2012'],
        np.where(
            dfporkpartisan['Ano'].between(2017, 2020), dfporkpartisan['MayorParty2016'],
            np.where(dfporkpartisan['Ano'] >= 2021, dfporkpartisan['MayorParty2020'], np.nan)
        )
    )

    # Criar a variável Partisanship comparando com a coluna 'Partido'
    dfporkpartisan['Partisanship'] = (dfporkpartisan['MayorParty'] == dfporkpartisan['Partido']).astype(int)

    # Retornar apenas as colunas 'Ano' e 'Partisanship'
    return dfporkpartisan[['IBGE','Ano', 'Partisanship','Emenda', 'pago', 'pagoMun']]

# Aplicar a função ao dfpork
dfpork_updated = merge_mayor_party(dfpork, MayorElection2012, MayorElection2016, MayorElection2020)





# In[62]:


dfpork_updated


# In[63]:


print(dfpork_updated['Partisanship'].unique())


# In[64]:


# Consolidating DF with informations on budget amendments


porkbarrel = dfpork_updated.groupby(['IBGE', 'Ano']).agg(
    PorkPaid=('pago', 'sum'),
    PorkPaidMun=('pagoMun', 'sum'),
    NumberAmmendments=('Emenda', pd.Series.nunique),
    Partisanship=('Partisanship', pd.Series.nunique),
    PartisanshipValue=('pago', lambda x: x[dfpork_updated.loc[x.index, 'Partisanship'] == 1].sum()),
    PartisanshipValueMun=('pagoMun', lambda x: x[dfpork_updated.loc[x.index, 'Partisanship'] == 1].sum())
).reset_index()

# Remove rows where UF is empty (NaN or an empty string)
porkbarrel = porkbarrel[porkbarrel['IBGE'] != 'nan']
 


# In[65]:



# Pivoting so that "Ano" becomes a suffix for the numerical columns
porkbarrel_pivoted = porkbarrel.pivot(index=['IBGE'], columns='Ano')

# Flatten the MultiIndex columns
porkbarrel_pivoted.columns = [f"{col[0]}_{col[1]}" for col in porkbarrel_pivoted.columns]

# Reset the index for a cleaner DataFrame
porkbarrel_pivoted.reset_index(inplace=True)



# In[66]:


porkbarrel_pivoted


# In[67]:


total_paid = porkbarrel['PorkPaid'].sum()
print(f"Total paid: {total_paid}")


# In[68]:


total_paiddMun = porkbarrel['PorkPaidMun'].sum()
print(f"TotalpaidMun: {total_paiddMun}")


# In[69]:


porkbarrel_pivoted = porkbarrel_pivoted.apply(pd.to_numeric, errors='coerce').astype('Int64')


# # Political Competition
# 
# Source: https://dadosabertos.tse.jus.br/dataset/resultados-2012/resource/c56f0ac5-efe7-4881-bbd9-0cab7fc96d32

# In[70]:


NEP2012 = pd.read_csv(
    r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\votacao_partido_munzona_2012_BRASIL.csv',
    engine='python', 
    delimiter=";",
    encoding='ISO-8859-1',  # Fix encoding issue
    index_col=False,
    dtype={'IBGE': np.int64}
)


# In[71]:


# Renaming columns
NEP2012  = NEP2012 .rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[72]:


NEP2016 = pd.read_csv(
    r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\votacao_partido_munzona_2016_BRASIL.csv',
    engine='python', 
    delimiter=";",
    encoding='ISO-8859-1',  # Fix encoding issue
    index_col=False,
    dtype={'IBGE': np.int64}
)


# In[73]:


# Renaming columns
NEP2016  = NEP2016 .rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[74]:


NEP2020 = pd.read_csv(
    r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\votacao_partido_munzona_2020_BRASIL.csv',
    engine='python', 
    delimiter=";",
    encoding='ISO-8859-1',  # Fix encoding issue
    index_col=False,
    dtype={'IBGE': np.int64}
)


# In[75]:


# Renaming columns
NEP2020  = NEP2020 .rename(columns={
    'SG_UF':'UF',
    'NM_UE':'MUNICIPIO'
})


# In[76]:


# Compute total votes per party (sum of nominal and legenda votes)
NEP2012['TotalVotesParty2012'] = NEP2012['QT_VOTOS_NOMINAIS'] + NEP2012['QT_VOTOS_LEGENDA']

# Group by UF, Municipio, and SG_PARTIDO to get total votes per party in each location
NEP2012_grouped = NEP2012.groupby(['UF', 'MUNICIPIO', 'SG_PARTIDO'])['TotalVotesParty2012'].sum().reset_index()

# Compute total votes per UF and Municipio
df_total_votes = NEP2012_grouped.groupby(['UF', 'MUNICIPIO'])['TotalVotesParty2012'].sum().reset_index()
df_total_votes = df_total_votes.rename(columns={'TotalVotesParty2012': 'TotalVotesMun2012'})


# Merge total votes per Municipio back to df_grouped
NEP2012_merged = NEP2012_grouped.merge(df_total_votes, on=['UF', 'MUNICIPIO'], how='left')


# Compute party vote share (p_i)
NEP2012_merged['p_i'] = NEP2012_merged['TotalVotesParty2012'] / NEP2012_merged['TotalVotesMun2012']

# Apply Golosov's formula: NEP = sum(1 / (1 - p_i^2))
NEP2012_nep = NEP2012_merged.groupby(['UF', 'MUNICIPIO']).apply(
    lambda x: (1 / (1 - x['p_i']**2)).sum()
).reset_index()

# Rename the column for clarity
NEP2012_nep.columns = ['UF', 'MUNICIPIO', 'NEP_Golosov2012']


# In[77]:


NEP2012_nep


# In[78]:


# Compute total votes per party (sum of nominal and legenda votes)
NEP2016['TotalVotesParty2016'] = NEP2016['QT_VOTOS_NOMINAIS'] + NEP2016['QT_VOTOS_LEGENDA']

# Group by UF, Municipio, and SG_PARTIDO to get total votes per party in each location
NEP2016_grouped = NEP2016.groupby(['UF', 'MUNICIPIO', 'SG_PARTIDO'])['TotalVotesParty2016'].sum().reset_index()

# Compute total votes per UF and Municipio
df_total_votes = NEP2016_grouped.groupby(['UF', 'MUNICIPIO'])['TotalVotesParty2016'].sum().reset_index()
df_total_votes = df_total_votes.rename(columns={'TotalVotesParty2016': 'TotalVotesMun2016'})


# Merge total votes per Municipio back to df_grouped
NEP2016_merged = NEP2016_grouped.merge(df_total_votes, on=['UF', 'MUNICIPIO'], how='left')


# Compute party vote share (p_i)
NEP2016_merged['p_i'] = NEP2016_merged['TotalVotesParty2016'] / NEP2016_merged['TotalVotesMun2016']

# Apply Golosov's formula: NEP = sum(1 / (1 - p_i^2))
NEP2016_nep = NEP2016_merged.groupby(['UF', 'MUNICIPIO']).apply(
    lambda x: (1 / (1 - x['p_i']**2)).sum()
).reset_index()

# Rename the column for clarity
NEP2016_nep.columns = ['UF', 'MUNICIPIO', 'NEP_Golosov2016']


# In[79]:


print(NEP2016.columns)


# In[80]:


# Compute total votes per party (sum of nominal and legenda votes)
NEP2020['TotalVotesParty2020'] = NEP2020['QT_VOTOS_NOMINAIS_VALIDOS'] + NEP2020['QT_TOTAL_VOTOS_LEG_VALIDOS']

# Group by UF, Municipio, and SG_PARTIDO to get total votes per party in each location
NEP2020_grouped = NEP2020.groupby(['UF', 'MUNICIPIO', 'SG_PARTIDO'])['TotalVotesParty2020'].sum().reset_index()

# Compute total votes per UF and Municipio
df_total_votes = NEP2020_grouped.groupby(['UF', 'MUNICIPIO'])['TotalVotesParty2020'].sum().reset_index()
df_total_votes = df_total_votes.rename(columns={'TotalVotesParty2020': 'TotalVotesMun2020'})

# Merge total votes per Municipio back to df_grouped
NEP2020_merged = NEP2020_grouped.merge(df_total_votes, on=['UF', 'MUNICIPIO'], how='left')

# Compute party vote share (p_i)
NEP2020_merged['p_i'] = NEP2020_merged['TotalVotesParty2020'] / NEP2020_merged['TotalVotesMun2020']

# Apply Golosov's formula: NEP = sum(1 / (1 - p_i^2))
NEP2020_nep = NEP2020_merged.groupby(['UF', 'MUNICIPIO']).apply(
    lambda x: (1 / (1 - x['p_i']**2)).sum()
).reset_index()

# Rename the column for clarity
NEP2020_nep.columns = ['UF', 'MUNICIPIO', 'NEP_Golosov2020']

# Save to CSV (optional)
NEP2020_nep.to_csv("NEP_Golosov_2020.csv", index=False)


# In[81]:


NEP2012_nep = remove_special_and_accented_characters(NEP2012_nep)


# In[82]:


NEP2016_nep = remove_special_and_accented_characters(NEP2016_nep)


# In[83]:


NEP2020_nep = remove_special_and_accented_characters(NEP2020_nep)


# In[84]:


# Lista de DataFrames a serem corrigidos
dataframes = [
    NEP2012_nep, NEP2016_nep, NEP2020_nep
]

# Dicionário de substituições
substituicoes = {
    "OLHO D AGUA DAS FLORES": "OLHO D'AGUA DAS FLORES",
    "OLHO D AGUA DO CASADO": "OLHO D'AGUA DO CASADO",
    "OLHO D AGUA GRANDE": "OLHO D'AGUA GRANDE",
    "TANQUE D ARCA": "TANQUE D'ARCA",
    "DIAS D AVILA": "DIAS D'AVILA",
    "QUINJINGUE": "QUIJINGUE",
    "XIQUE-XIQUE": "XIQUEXIQUE",
    "ITAPAGE": "ITAPAJE",
    "SAO JOAO D ALIANCA": "SAO JOAO DA ALIANCA",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "APICUM-ACU": "APICUMACU",
    "CONCEICAO DO LAGO-ACU": "CONCEICAO DO LAGOACU",
    "OLHO D AGUA DAS CUNHAS": "OLHO D'AGUA DAS CUNHAS",
    "PINDARE-MIRIM": "PINDAREMIRIM",
    "DONA EUSEBIA": "DONA EUZEBIA",
    "GUARDA-MOR": "GUARDAMOR",
    "OLHOS D AGUA": "OLHOS D'AGUA",
    "PINGO D AGUA": "PINGO D'AGUA",
    "SAPUCAI-MIRIM": "SAPUCAIMIRIM",
    "SEM PEIXE": "SEMPEIXE",
    "SAO THOME DAS LETRAS": "SAO TOME DAS LETRAS",
    "CONQUISTA D OESTE": "CONQUISTA DO OESTE",
    "FIGUEIROPOLIS D OESTE": "FIGUEIROPOLIS D'OESTE",
    "GLORIA D OESTE": "GLORIA D'OESTE",
    "LAMBARI D OESTE": "LAMBARI D'OESTE",
    "MIRASSOL D OESTE": "MIRASSOL D'OESTE",
    "ELDORADO DOS CARAJAS": "ELDORADO DOS CARAJAS",
    "IGARAPE-ACU": "IGARAPEACU",
    "IGARAPE-MIRI": "IGARAPEMIRI",
    "PAU D ARCO": "PAU D'ARCO",
    "PEIXE-BOI": "PEIXEBOI",
    "SANTA ISABEL DO PARA": "SANTA ISABEL DO PARA",
    "TOME-ACU": "TOMEACU",
    "MAE D AGUA": "MAE D'AGUA",
    "OLHO D AGUA": "OLHO D'AGUA",
    "SAO DOMINGOS DE POMBAL": "SAO DOMINGOS",
    "BELEM DE SAO FRANCISCO": "BELEM DO SAO FRANCISCO",
    "IGUARACI": "IGUARACY",
    "BARRA D ALCANTARA": "BARRA D'ALCANTARA",
    "OLHO D AGUA DO PIAUI": "OLHO D'AGUA DO PIAUI",
    "PAU D ARCO DO PIAUI": "PAU DARCO DO PIAUI",
    "DIAMANTE D OESTE": "DIAMANTE DO OESTE",
    "ITAPEJARA D OESTE": "ITAPEJARA D'OESTE",
    "PEROLA D OESTE": "PEROLA D'OESTE",
    "RANCHO ALEGRE D OESTE": "RANCHO ALEGRE DO OESTE",
    "SAO JORGE D OESTE": "SAO JORGE DO OESTE",
    "TRAJANO DE MORAIS": "TRAJANO DE MORAES",
    "VARRE-SAI": "VARRESAI",
    "ASSU": "ACU",
    "BOA SAUDE": "BOA SAUDE",
    "CEARA-MIRIM": "CEARAMIRIM",
    "GOVERNADOR DIX-SEPT ROSADO": "GOVERNADOR DIXSEPT ROSADO",
    "LAGOA D ANTA": "LAGOA D'ANTA",
    "OLHO D AGUA DO BORGES": "OLHO D'AGUA DO BORGES",
    "VENHA-VER": "VENHAVER",
    "JI-PARANA": "JIPARANA",
    "NOVA BRASILANDIA DO OESTE": "NOVA BRASILANDIA DOESTE",
    "SANTA LUZIA DO OESTE": "SANTA LUZIA D'OESTE",
    "ENTRE-IJUIS": "ENTREIJUIS",
    "NAO-ME-TOQUE": "NAOMETOQUE",
    "XANGRI-LA": "XANGRILA",
    "GRAO-PARA": "GRAOPARA",
    "HERVAL D OESTE": "HERVAL D'OESTE",
    "LUIS ALVES": "LUIS ALVES",
    "AMPARO DE SAO FRANCISCO": "AMPARO DO SAO FRANCISCO",
    "GRACCHO CARDOSO": "GRACHO CARDOSO",
    "ITAPORANGA D AJUDA": "ITAPORANGA DA AJUDA",
    "ESPIGAO D OESTE": "ESPIGAO DO OESTE",
    "SANTA BARBARA DOESTE": "SANTA BARBARA DOESTE",
    "SANTA CLARA D OESTE": "SANTA CLARA D'OESTE",
    "SANTA RITA D OESTE": "SANTA RITA DO OESTE",
    "SITIO D ABADIA": "SITIO D'ABADIA",
    "BRASILIA": "BRASILIA",
    "OLHOS D'AGUA": "OLHOSD'AGUA",
    "PINGO D'AGUA": "PINGODAGUA",
    "GLORIA D'OESTE": "GLORIA DO OESTE",
    "ELDORADO DOS CARAJAS":"ELDORADO DO CARAJAS",
    "PAU D'ARCO":"PAU DARCO",
    "SANTA ISABEL DO PARA":"SANTA ISABEL",
    "MAE D'AGUA":"MAE DAGUA",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE", 
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D'OESTE",
    "BOA SAUDE":"JANUARIO CICCO",
    "LUIS ALVES":"LUIZ ALVES",
    "APARECIDA D OESTE":"APARECIDA D'OESTE", 
    "ARCO-IRIS": "ARCOIRIS", 
    "EMBU-GUACU":"EMBUGUACU",
    "ESTRELA D OESTE":"ESTRELA DO OESTE",
    "GUARANI D OESTE":"GUARANI D'OESTE", 
    "PALMEIRA D OESTE":"PALMEIRA D'OESTE",
    "PARIQUERA-ACU": "PARIQUERAACU",
    "SANTA BARBARA D OESTE":"SANTA BARBARA DO OESTE",
    "SAO JOAO DO PAU D ALHO":"SAO JOAO DO PAU D'ALHO",
    "SAO LUIS DO PARAITINGA":"SAO LUIZ DO PARAITINGA", 
    "COUTO DE MAGALHAES":"COUTO MAGALHAES", 
    "FORTALEZA DO TABOCAO":"TABOCAO",
    "SAO VALERIO DA NATIVIDADE":"SAO VALERIO",
    "ITAPEJARA D'OESTE":"ITAPEJARA DO OESTE",
    "RANCHO ALEGRE DO OESTE": "RANCHO ALEGRE D´OESTE",
    "SAO JORGE DO OESTE":"SAO JORGE D´OESTE",
    "ESTRELA DO OESTE":"ESTRELA",
    "SAO JOAO D'ALIANCA":"SAO JOAO DA ALIANCA",
    "CONQUISTA D'OESTE":"CONQUISTA DO OESTE", 
    "PAU D'ARCO DO PIAUI":"PAU DARCO DO PIAUI",
    "DIAMANTE D'OESTE": "DIAMANTE DO OESTE",
    "ITAPORANGA D'AJUDA":"ITAPORANGA DA AJUDA",
    "ESTRELA D'OESTE":"ESTRELA",
    "SANTA BARBARA D'OESTE":"SANTA BARBARA",
    "SANTA RITA D'OESTE":"SANTA RITA",
    "ALTA FLORESTA D'OESTE": "ALTA FLORESTA DO OESTE",
    "MANAUS":"MANAUS",
    "AUGUSTO SEVERO":"SAO GONCALO DO AMARANTE",
    "IJUIS":"ENTREIJUIS",
    "ADUSTINA":"ADUSTINA",
    "XIQUE":"XIQUEXIQUE",
    "GUAJARAMIM":"GUAJARAMIRIM"
}

# Aplicar as substituições em todos os DataFrames
for df in dataframes:
    df['MUNICIPIO'] = df['MUNICIPIO'].replace(substituicoes)


# In[85]:


#Including IBGECode - NEP2012_nep

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
    "TO_FORTALEZA":" TO_TABOCAO",
    "BA_CAMACA":"BA_CAMACAN",
    "RN_AREZ":"RN_ARES",
    "MA_SAOFELIXDEBALSAS": "MA_SAOFELIXDEBALSAS",
    "MG_PINGOD'AGUA":"MG_PINGODAGUA",
    "MT_GLORIAD'OESTE":"MT_GLORIADOOESTE",
    "PA_PAUD'ARCO":"PA_PAUDARCO",
    "PB_MAED'AGUA":"PB_MAEDAGUA",
    "PR_ITAPEJARAD'OESTE":"PR_ITAPEJARADOOESTE",
    "PR_RANCHOALEGREDOOESTE":"PR_RANCHOALEGRED'OESTE",
    "PR_SAOJORGEDOOESTE":"PR_SAOJORGED'OESTE",
    "SP_ESTRELADOOESTE":"SP_ESTRELADOESTE",
    "SP_SANTABARBARADOOESTE":"SP_SANTABARBARADOESTE",
    "TO_PAUD'ARCO":"TO_PAUDARCO"
     
}

# Criar chave única para dfpork e IBGE
NEP2012_nep['CHAVE_UF_MUNICIPIO'] = NEP2012_nep.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
NEP2012_nep['CHAVE_UF_MUNICIPIO'] = NEP2012_nep['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
NEP2012_nep = NEP2012_nep.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = NEP2012_nep[NEP2012_nep['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
NEP2012_nep = NEP2012_nep[NEP2012_nep['CHAVE_UF_MUNICIPIO'].notna() & (NEP2012_nep['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[86]:


#Including IBGECode - NEP2016_nep

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
    "TO_FORTALEZA":" TO_TABOCAO",
    "BA_CAMACA":"BA_CAMACAN",
    "RN_AREZ":"RN_ARES",
    "MA_SAOFELIXDEBALSAS": "MA_SAOFELIXDEBALSAS",
    "MG_PINGOD'AGUA":"MG_PINGODAGUA",
    "MT_GLORIAD'OESTE":"MT_GLORIADOOESTE",
    "PA_PAUD'ARCO":"PA_PAUDARCO",
    "PB_MAED'AGUA":"PB_MAEDAGUA",
    "PR_ITAPEJARAD'OESTE":"PR_ITAPEJARADOOESTE",
    "PR_RANCHOALEGREDOOESTE":"PR_RANCHOALEGRED'OESTE",
    "PR_SAOJORGEDOOESTE":"PR_SAOJORGED'OESTE",
    "SP_ESTRELADOOESTE":"SP_ESTRELADOESTE",
    "SP_SANTABARBARADOOESTE":"SP_SANTABARBARADOESTE",
    "TO_PAUD'ARCO":"TO_PAUDARCO",
    "RO_ALTAFLORESTADOESTE": "RO_ALTAFLORESTADOOESTE"
     
}

# Criar chave única para dfpork e IBGE
NEP2016_nep['CHAVE_UF_MUNICIPIO'] = NEP2016_nep.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
NEP2016_nep['CHAVE_UF_MUNICIPIO'] = NEP2016_nep['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
NEP2016_nep = NEP2016_nep.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = NEP2016_nep[NEP2012_nep['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
NEP2016_nep = NEP2016_nep[NEP2016_nep['CHAVE_UF_MUNICIPIO'].notna() & (NEP2016_nep['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# In[87]:


#Including IBGECode - NEP2020_nep

# Função para normalizar nomes, remover acentos e espaços
def criar_chave(uf, municipio):
    if pd.isna(uf) or pd.isna(municipio):
        return ""
    return unidecode.unidecode(f"{uf.strip()}_{municipio.strip()}").replace(" ", "")

# Dicionário de correções manuais das chaves
correcao_chaves = {
    "SP_SANTABARBARA": "SP_SANTABARBARADOESTE",
    "RO_PARANA": "RO_JIPARANA",
    "RO_ALVORADAD'OESTE": "RO_ALVORADADOOESTE",
    "RO_GUAJARAMIRIM": "RO_GUAJARA-MIRIM",
    "RO_ESPIGAOD'OESTE": "RO_ESPIGAODOOESTE",
    "RO_MACHADINHOD'OESTE": "RO_MACHADINHODOOESTE",
    "RO_SAOFELIPED'OESTE": "RO_SAOFELIPEDOOESTE",
    "RO_NOVABRASILANDIAD'OESTE": "RO_NOVABRASILANDIADOESTE",
    "MG_PEIXE": "MG_SEMPEIXE",
    "RS_SANT'ANADOLIVRAMENTO": "RS_SANTANADOLIVRAMENTO",
    "RS_TOQUE": "RS_NAOMETOQUE",
    "MG_PINGODAAGUA": "MG_PINGODAAGUA",
    "RO_MIRIM": "RO_GUAJARA-MIRIM",
    "SP_EMBUGACU": "SP_EMBUGUACU",
    "SP_GUACU": "SP_MOGIGUACU",
    "SP_SANTARITA": "SP_SANTARITADOOESTE",
    "MG_OLHOSDAGUA": "MG_OLHOSD'AGUA",
    "PA_ACU": "PA_TOMEACU",
    "SP_ESTRELA": "SP_ESTRELADONORTE",
    "SP_ACU": "SP_EMBUGUACU",
    "RN_D'AGUADOBORGES": "RN_OLHOD'AGUADOBORGES",
    "RN_MIRIM": "RN_PARNAMIRIM",
    "MG_AMPARODASERRA": "MG_AMPARODOSERRA",
    "MA_ACU": "MA_APICUMACU",
    "MG_MIRIM": "MG_MANHUMIRIM",
    "RJ_SAI": "RJ_VARRESAI",
    "RN_SEPTROSADO": "RN_GOVERNADORDIXSEPTROSADO",
    "MA_MIRIM": "MA_PINDAREMIRIM",
    "RS_LA": "RS_XANGRILA",
    "RN_VER": "RN_VENHAVER",
    "SP_MIRIM": "SP_BIRITIBAMIRIM",
    "MG_PINGODAAGUA":"MG_PINGODAGUA",
    "PA_SANTAISABEL":"PA_SANTAIZABELDOPARA",
    "SC_PRESIDENTECASTELOBRANCO":"SC_PRESIDENTECASTELLOBRANCO",
    "TO_FORTALEZA":" TO_TABOCAO",
    "BA_CAMACA":"BA_CAMACAN",
    "RN_AREZ":"RN_ARES",
    "MA_SAOFELIXDEBALSAS": "MA_SAOFELIXDEBALSAS",
    "MG_PINGOD'AGUA":"MG_PINGODAGUA",
    "MT_GLORIAD'OESTE":"MT_GLORIADOOESTE",
    "PA_PAUD'ARCO":"PA_PAUDARCO",
    "PB_MAED'AGUA":"PB_MAEDAGUA",
    "PR_ITAPEJARAD'OESTE":"PR_ITAPEJARADOOESTE",
    "PR_RANCHOALEGREDOOESTE":"PR_RANCHOALEGRED'OESTE",
    "PR_SAOJORGEDOOESTE":"PR_SAOJORGED'OESTE",
    "SP_ESTRELADOOESTE":"SP_ESTRELADOESTE",
    "SP_SANTABARBARADOOESTE":"SP_SANTABARBARADOESTE",
    "TO_PAUD'ARCO":"TO_PAUDARCO",
    "RO_ALTAFLORESTADOESTE": "RO_ALTAFLORESTADOOESTE",
    "RO_MACHADINHODOESTE":"RO_MACHADINHODOOESTE",
    "RO_SANTALUZIADOESTE": "RO_SANTALUZIAD'OESTE",
    "RO_SAOFELIPEDOESTE":"RO_SAOFELIPEDOOESTE"
     
}

# Criar chave única para dfpork e IBGE
NEP2020_nep['CHAVE_UF_MUNICIPIO'] = NEP2020_nep.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)
IBGE['CHAVE_UF_MUNICIPIO'] = IBGE.apply(lambda x: criar_chave(x['UF'], x['MUNICIPIO']), axis=1)

# Aplicar correções manuais nas chaves do dfpork
NEP2020_nep['CHAVE_UF_MUNICIPIO'] = NEP2020_nep['CHAVE_UF_MUNICIPIO'].replace(correcao_chaves)

# Realizar o merge usando a chave única ajustada
NEP2020_nep = NEP2020_nep.merge(IBGE[['CHAVE_UF_MUNICIPIO', 'IBGE']], on='CHAVE_UF_MUNICIPIO', how='left')

# Identificar municípios que ainda não foram encontrados
municipios_nao_encontrados = NEP2020_nep[NEP2020_nep['IBGE'].isna()][['UF', 'MUNICIPIO', 'CHAVE_UF_MUNICIPIO']].drop_duplicates()

# Exibir municípios não encontrados com a chave utilizada
if not municipios_nao_encontrados.empty:
    print("Municípios ainda não encontrados após uso da chave única:")
    print(municipios_nao_encontrados.to_string(index=False))
else:
    print("Todos os municípios foram localizados corretamente!")

# Remover registros onde CHAVE_UF_MUNICIPIO é NaN ou vazio
NEP2020_nep = NEP2020_nep[NEP2020_nep['CHAVE_UF_MUNICIPIO'].notna() & (NEP2020_nep['CHAVE_UF_MUNICIPIO'] != "")]

print("Processamento concluído com as correções aplicadas!")


# # DEPENDENT VARIABLE - NUMBER OF CAREER AND POLITICAL EMPLOYEES AT THE MUNICIPAL LEVEL
# 

# #Measures career employees (Estatutário + Estatutário RGPS) e patronage (Não Estatutário). All municipal juridic nature. Source: RAIS/MTE https://bi.mte.gov.br/bgcaged/caged_rais_vinculo_id_2021/caged_rais_vinculo_basico_2021_tab.php

# In[2]:


RH2011 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2011.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[3]:


RH2012 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2012.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[4]:


RH2013 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2013.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[5]:


RH2014 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2014.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[6]:


RH2015 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2015.csv', engine = 'python',  delimiter=";", index_col=False,    encoding='latin1')


# In[7]:


RH2016 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2016.csv', engine = 'python',  delimiter=";", index_col=False,    encoding='latin1')


# In[8]:


RH2017 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2017.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[9]:


RH2018 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2018.csv', engine = 'python',  delimiter=";",     encoding='latin1')


# In[10]:


RH2019 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2019.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[11]:


RH2020 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2020.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[12]:


RH2021 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmunicipal2021.csv', engine = 'python',  delimiter=";", index_col=False,     encoding='latin1')


# In[13]:


RH2021


# # Control variables

# In[110]:


# Voter turn-out source: TSE
Electorate =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Eleicoes\EleitoradoComparecimentoSTATA.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})


# In[111]:


Electorate = Electorate.apply(pd.to_numeric, errors='coerce').astype('Int64')


# In[112]:


Electorate


# In[113]:


# Economic indicators Source: IBGE
Eco2015 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2015.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2016 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2016.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2017 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2017.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2018 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2018.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2019 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2019.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2020 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2020.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})
Eco2021 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Eco2021.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})


# In[114]:


# Population Source: IBGE
Populacao2012a2021 = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\IBGE\Populacao2012a2021.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE7': np.int64})


# In[115]:


Populacao2012a2021


# In[116]:


# Poverty : Source CadUnico
Cadunico =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Cadúnico\CadUnico.csv', engine = 'python',  delimiter=";", index_col=False, dtype={'IBGE': np.int64})
Cadunico['IBGE'] = Cadunico['IBGE'].astype(object)


# In[117]:


Cadunico = Cadunico.apply(pd.to_numeric, errors='coerce').astype('Int64')


# In[118]:


Cadunico


# In[119]:


#Municipal revenues

Finbra2013 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2013.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2014 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2014.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2015 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2015.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2016 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2016.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2017 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2017.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2018 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2018.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2019 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2019.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2020 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2020.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
Finbra2021 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2021.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')


# In[120]:


Finbra2015


# In[121]:


Finbra2013['Valor'] = Finbra2013['Valor'].astype(int)
Finbra2013['Valor'] = pd.to_numeric(Finbra2015['Valor'])


# In[122]:


Finbra2014['Valor'] = Finbra2014['Valor'].astype('Int64')
Finbra2014['Valor'] = pd.to_numeric(Finbra2014['Valor'])


# In[123]:


Finbra2015['Valor'] = Finbra2015['Valor'].astype(int)
Finbra2015['Valor'] = pd.to_numeric(Finbra2015['Valor'])


# In[124]:


Finbra2015


# In[125]:


Finbra2016['Valor'] = Finbra2016['Valor'].astype(int)
Finbra2016['Valor'] = pd.to_numeric(Finbra2016['Valor'])


# In[126]:


Finbra2017['Valor'] = Finbra2017['Valor'].astype(int)
Finbra2017['Valor'] = pd.to_numeric(Finbra2017['Valor'])


# In[127]:


Finbra2018['Valor'] = Finbra2018['Valor'].astype(int)
Finbra2018['Valor'] = pd.to_numeric(Finbra2018['Valor'])


# In[128]:


Finbra2019['Valor'] = Finbra2019['Valor'].astype(int)
Finbra2019['Valor'] = pd.to_numeric(Finbra2019['Valor'])


# In[129]:


Finbra2020['Valor'] = Finbra2020['Valor'].astype(int)
Finbra2020['Valor'] = pd.to_numeric(Finbra2020['Valor'])


# In[130]:


Finbra2021['Valor'] = Finbra2021['Valor'].astype(int)
Finbra2021['Valor'] = pd.to_numeric(Finbra2021['Valor'])


# In[131]:


print(Finbra2020.columns)


# In[132]:


print(Finbra2015.columns)


# In[133]:


Finbra2015


# In[134]:


Finbra2013filt = Finbra2013[Finbra2013['Identificador da Conta'] == 'siconfi-cor_TotalReceitas']

Finbra2014filt = Finbra2014[Finbra2014['Identificador da Conta'] == 'siconfi-cor_TotalReceitas']

Finbra2015filt = Finbra2015[Finbra2015['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2016filt = Finbra2016[Finbra2016['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2017filt = Finbra2017[Finbra2017['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2018filt = Finbra2018[Finbra2018['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2019filt = Finbra2019[Finbra2019['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2020filt = Finbra2020[Finbra2020['Id'] == 'siconfi-cor_TotalReceitas']

Finbra2021filt = Finbra2021[Finbra2021['Id'] == 'siconfi-cor_TotalReceitas']


# In[135]:


Finbra2013filt


# In[136]:


Finbragrouped2013 = Finbra2013filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2013 = Finbragrouped2013.rename(columns={'Valor': 'MunRevenue2013'})
Finbragrouped2013 = Finbragrouped2013.rename(columns={'IBGE': 'IBGE7'})


# In[137]:


Finbragrouped2014 = Finbra2014filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2014['Valor'] = Finbragrouped2014['Valor'].astype(str).str.rstrip('.0')
Finbragrouped2014 = Finbragrouped2014.rename(columns={'Valor': 'MunRevenue2014'})
Finbragrouped2014 = Finbragrouped2014.rename(columns={'IBGE': 'IBGE7'})


# In[138]:


Finbragrouped2015 = Finbra2015filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2015.rename(columns={'Valor': 'MunRevenue2015'})
Finbragrouped2015 = Finbragrouped2015.rename(columns={'Valor': 'MunRevenue2015'})
Finbragrouped2015 = Finbragrouped2015.rename(columns={'IBGE': 'IBGE7'})


# In[139]:


Finbragrouped2016 = Finbra2016filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2016.rename(columns={'Valor': 'MunRevenue2016'})
Finbragrouped2016 = Finbragrouped2016.rename(columns={'Valor': 'MunRevenue2016'})
Finbragrouped2016 = Finbragrouped2016.rename(columns={'IBGE': 'IBGE7'})


# In[140]:


Finbragrouped2017 = Finbra2017filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2017.rename(columns={'Valor': 'MunRevenue2017'})
Finbragrouped2017 = Finbragrouped2017.rename(columns={'Valor': 'MunRevenue2017'})
Finbragrouped2017 = Finbragrouped2017.rename(columns={'IBGE': 'IBGE7'})


# In[141]:


Finbragrouped2018 = Finbra2018filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2018.rename(columns={'Valor': 'MunRevenue2018'})
Finbragrouped2018 = Finbragrouped2018.rename(columns={'Valor': 'MunRevenue2018'})
Finbragrouped2018 = Finbragrouped2018.rename(columns={'IBGE': 'IBGE7'})


# In[142]:


Finbragrouped2019 = Finbra2019filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2019.rename(columns={'Valor': 'MunRevenue2019'})
Finbragrouped2019 = Finbragrouped2019.rename(columns={'Valor': 'MunRevenue2019'})
Finbragrouped2019 = Finbragrouped2019.rename(columns={'IBGE': 'IBGE7'})


# In[143]:


Finbragrouped2020 = Finbra2020filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2020.rename(columns={'Valor': 'MunRevenue2020'})
Finbragrouped2020 = Finbragrouped2020.rename(columns={'Valor': 'MunRevenue2020'})
Finbragrouped2020 = Finbragrouped2020.rename(columns={'IBGE': 'IBGE7'})


# In[144]:


Finbragrouped2021 = Finbra2021filt.groupby('IBGE')['Valor'].sum().reset_index()
Finbragrouped2021.rename(columns={'Valor': 'MunRevenue2021'})
Finbragrouped2021 = Finbragrouped2021.rename(columns={'Valor': 'MunRevenue2021'})
Finbragrouped2021= Finbragrouped2021.rename(columns={'IBGE': 'IBGE7'})


# In[145]:


Finbragrouped2015 = Finbragrouped2015.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2016 = Finbragrouped2016.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2017 = Finbragrouped2017.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2018 = Finbragrouped2018.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2019 = Finbragrouped2019.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2020 = Finbragrouped2020.apply(pd.to_numeric, errors='coerce').astype('Int64')
Finbragrouped2021 = Finbragrouped2021.apply(pd.to_numeric, errors='coerce').astype('Int64')


# In[32]:


#Municipal expenditures


FinbraExpenditures2015 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2015despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2016 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2016despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2017 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2017despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2018 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2018despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2019 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2019despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2020 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2020despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2021 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2021despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')
FinbraExpenditures2022 =  pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Recursos\finbra2022despesasmunicipais.csv', engine = 'python',  delimiter=";", index_col=False, encoding='latin1')


# In[33]:


# Consultant hiring expenditures

FinbraExpenditures2015filtconsult = FinbraExpenditures2015[FinbraExpenditures2015['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2016filtconsult = FinbraExpenditures2016[FinbraExpenditures2016['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2017filtconsult = FinbraExpenditures2017[FinbraExpenditures2017['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2018filtconsult = FinbraExpenditures2018[FinbraExpenditures2018['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2019filtconsult = FinbraExpenditures2019[FinbraExpenditures2019['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2020filtconsult = FinbraExpenditures2020[FinbraExpenditures2020['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2021filtconsult = FinbraExpenditures2021[FinbraExpenditures2021['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]
FinbraExpenditures2022filtconsult = FinbraExpenditures2022[FinbraExpenditures2022['Conta'].str.contains('Serviços de Consultoria', case=False, na=False)]


# In[34]:


# Consultant hiring expenditures

FinbraExpenditures2015filtconsultgrouped = FinbraExpenditures2015filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015filtconsultgrouped = FinbraExpenditures2015filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2015'})
FinbraExpenditures2015filtconsultgrouped = FinbraExpenditures2015filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2016
FinbraExpenditures2016filtconsultgrouped = FinbraExpenditures2016filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016filtconsultgrouped = FinbraExpenditures2016filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2016'})
FinbraExpenditures2016filtconsultgrouped = FinbraExpenditures2016filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017filtconsultgrouped = FinbraExpenditures2017filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017filtconsultgrouped = FinbraExpenditures2017filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2017'})
FinbraExpenditures2017filtconsultgrouped = FinbraExpenditures2017filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018filtconsultgrouped = FinbraExpenditures2018filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018filtconsultgrouped = FinbraExpenditures2018filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2018'})
FinbraExpenditures2018filtconsultgrouped = FinbraExpenditures2018filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019filtconsultgrouped = FinbraExpenditures2019filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019filtconsultgrouped = FinbraExpenditures2019filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2019'})
FinbraExpenditures2019filtconsultgrouped = FinbraExpenditures2019filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020filtconsultgrouped = FinbraExpenditures2020filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020filtconsultgrouped = FinbraExpenditures2020filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2020'})
FinbraExpenditures2020filtconsultgrouped = FinbraExpenditures2020filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021filtconsultgrouped = FinbraExpenditures2021filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021filtconsultgrouped = FinbraExpenditures2021filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2021'})
FinbraExpenditures2021filtconsultgrouped = FinbraExpenditures2021filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022filtconsultgrouped = FinbraExpenditures2022filtconsult.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022filtconsultgrouped = FinbraExpenditures2022filtconsultgrouped.rename(columns={'Valor': 'MunConsultantExp2022'})
FinbraExpenditures2022filtconsultgrouped = FinbraExpenditures2022filtconsultgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[35]:


# Another third part services

# 2015
FinbraExpenditures2015filtthirdpart = FinbraExpenditures2015[FinbraExpenditures2015['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2016
FinbraExpenditures2016filtthirdpart = FinbraExpenditures2016[FinbraExpenditures2016['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2017
FinbraExpenditures2017filtthirdpart = FinbraExpenditures2017[FinbraExpenditures2017['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2018
FinbraExpenditures2018filtthirdpart = FinbraExpenditures2018[FinbraExpenditures2018['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2019
FinbraExpenditures2019filtthirdpart = FinbraExpenditures2019[FinbraExpenditures2019['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2020
FinbraExpenditures2020filtthirdpart = FinbraExpenditures2020[FinbraExpenditures2020['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2021
FinbraExpenditures2021filtthirdpart = FinbraExpenditures2021[FinbraExpenditures2021['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]

# 2022
FinbraExpenditures2022filtthirdpart = FinbraExpenditures2022[FinbraExpenditures2022['Conta'].str.contains('Outros Serviços de Terceiros', case=False, na=False)]


# In[44]:


# Another third part services

# 2016
FinbraExpenditures2015filtthirdpartgrouped = FinbraExpenditures2015filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015filtthirdpartgrouped = FinbraExpenditures2015filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2015'})
FinbraExpenditures2015filtthirdpartgrouped = FinbraExpenditures2015filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# 2016
FinbraExpenditures2016filtthirdpartgrouped = FinbraExpenditures2016filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016filtthirdpartgrouped = FinbraExpenditures2016filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2016'})
FinbraExpenditures2016filtthirdpartgrouped = FinbraExpenditures2016filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017filtthirdpartgrouped = FinbraExpenditures2017filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017filtthirdpartgrouped = FinbraExpenditures2017filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2017'})
FinbraExpenditures2017filtthirdpartgrouped = FinbraExpenditures2017filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018filtthirdpartgrouped = FinbraExpenditures2018filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018filtthirdpartgrouped = FinbraExpenditures2018filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2018'})
FinbraExpenditures2018filtthirdpartgrouped = FinbraExpenditures2018filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019filtthirdpartgrouped = FinbraExpenditures2019filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019filtthirdpartgrouped = FinbraExpenditures2019filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2019'})
FinbraExpenditures2019filtthirdpartgrouped = FinbraExpenditures2019filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020filtthirdpartgrouped = FinbraExpenditures2020filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020filtthirdpartgrouped = FinbraExpenditures2020filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2020'})
FinbraExpenditures2020filtthirdpartgrouped = FinbraExpenditures2020filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021filtthirdpartgrouped = FinbraExpenditures2021filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021filtthirdpartgrouped = FinbraExpenditures2021filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2021'})
FinbraExpenditures2021filtthirdpartgrouped = FinbraExpenditures2021filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022filtthirdpartgrouped = FinbraExpenditures2022filtthirdpart.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022filtthirdpartgrouped = FinbraExpenditures2022filtthirdpartgrouped.rename(columns={'Valor': 'MunThirdPart2022'})
FinbraExpenditures2022filtthirdpartgrouped = FinbraExpenditures2022filtthirdpartgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[37]:


# Transfers to nonprofit sector


# 2015
FinbraExpenditures2015nonprofits = FinbraExpenditures2015[FinbraExpenditures2015['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)]

# 2016
FinbraExpenditures2016nonprofits = FinbraExpenditures2016[
    FinbraExpenditures2016['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2017
FinbraExpenditures2017nonprofits = FinbraExpenditures2017[
    FinbraExpenditures2017['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2018
FinbraExpenditures2018nonprofits = FinbraExpenditures2018[
    FinbraExpenditures2018['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2019
FinbraExpenditures2019nonprofits = FinbraExpenditures2019[
    FinbraExpenditures2019['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2020
FinbraExpenditures2020nonprofits = FinbraExpenditures2020[
    FinbraExpenditures2020['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2021
FinbraExpenditures2021nonprofits = FinbraExpenditures2021[
    FinbraExpenditures2021['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]

# 2022
FinbraExpenditures2022nonprofits = FinbraExpenditures2022[
    FinbraExpenditures2022['Conta'].str.contains('Transferências a Instituições Privadas sem Fins Lucrativos', case=False, na=False)
]


# In[38]:


# Transfers to nonprofit sector

# 2015
FinbraExpenditures2015nonprofitsgrouped = FinbraExpenditures2015nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015nonprofitsgrouped = FinbraExpenditures2015nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2015'})
FinbraExpenditures2015nonprofitsgrouped = FinbraExpenditures2015nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2016
FinbraExpenditures2016nonprofitsgrouped = FinbraExpenditures2016nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016nonprofitsgrouped = FinbraExpenditures2016nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2016'})
FinbraExpenditures2016nonprofitsgrouped = FinbraExpenditures2016nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017nonprofitsgrouped = FinbraExpenditures2017nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017nonprofitsgrouped = FinbraExpenditures2017nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2017'})
FinbraExpenditures2017nonprofitsgrouped = FinbraExpenditures2017nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018nonprofitsgrouped = FinbraExpenditures2018nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018nonprofitsgrouped = FinbraExpenditures2018nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2018'})
FinbraExpenditures2018nonprofitsgrouped = FinbraExpenditures2018nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019nonprofitsgrouped = FinbraExpenditures2019nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019nonprofitsgrouped = FinbraExpenditures2019nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2019'})
FinbraExpenditures2019nonprofitsgrouped = FinbraExpenditures2019nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020nonprofitsgrouped = FinbraExpenditures2020nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020nonprofitsgrouped = FinbraExpenditures2020nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2020'})
FinbraExpenditures2020nonprofitsgrouped = FinbraExpenditures2020nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021nonprofitsgrouped = FinbraExpenditures2021nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021nonprofitsgrouped = FinbraExpenditures2021nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2021'})
FinbraExpenditures2021nonprofitsgrouped = FinbraExpenditures2021nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022nonprofitsgrouped = FinbraExpenditures2022nonprofits.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022nonprofitsgrouped = FinbraExpenditures2022nonprofitsgrouped.rename(columns={'Valor': 'MunNonProfitTransfer2022'})
FinbraExpenditures2022nonprofitsgrouped = FinbraExpenditures2022nonprofitsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[39]:


# Hiring for Determined Time Contract

# 2015
FinbraExpenditures2015temporary = FinbraExpenditures2015[
    FinbraExpenditures2015['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2015temporarygrouped = FinbraExpenditures2015temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015temporarygrouped = FinbraExpenditures2015temporarygrouped.rename(columns={'Valor': 'MunTempContract2015'})
FinbraExpenditures2015temporarygrouped = FinbraExpenditures2015temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2016
FinbraExpenditures2016temporary = FinbraExpenditures2016[
    FinbraExpenditures2016['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2016temporarygrouped = FinbraExpenditures2016temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016temporarygrouped = FinbraExpenditures2016temporarygrouped.rename(columns={'Valor': 'MunTempContract2016'})
FinbraExpenditures2016temporarygrouped = FinbraExpenditures2016temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017temporary = FinbraExpenditures2017[
    FinbraExpenditures2017['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2017temporarygrouped = FinbraExpenditures2017temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017temporarygrouped = FinbraExpenditures2017temporarygrouped.rename(columns={'Valor': 'MunTempContract2017'})
FinbraExpenditures2017temporarygrouped = FinbraExpenditures2017temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018temporary = FinbraExpenditures2018[
    FinbraExpenditures2018['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2018temporarygrouped = FinbraExpenditures2018temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018temporarygrouped = FinbraExpenditures2018temporarygrouped.rename(columns={'Valor': 'MunTempContract2018'})
FinbraExpenditures2018temporarygrouped = FinbraExpenditures2018temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019temporary = FinbraExpenditures2019[
    FinbraExpenditures2019['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2019temporarygrouped = FinbraExpenditures2019temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019temporarygrouped = FinbraExpenditures2019temporarygrouped.rename(columns={'Valor': 'MunTempContract2019'})
FinbraExpenditures2019temporarygrouped = FinbraExpenditures2019temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020temporary = FinbraExpenditures2020[
    FinbraExpenditures2020['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2020temporarygrouped = FinbraExpenditures2020temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020temporarygrouped = FinbraExpenditures2020temporarygrouped.rename(columns={'Valor': 'MunTempContract2020'})
FinbraExpenditures2020temporarygrouped = FinbraExpenditures2020temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021temporary = FinbraExpenditures2021[
    FinbraExpenditures2021['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2021temporarygrouped = FinbraExpenditures2021temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021temporarygrouped = FinbraExpenditures2021temporarygrouped.rename(columns={'Valor': 'MunTempContract2021'})
FinbraExpenditures2021temporarygrouped = FinbraExpenditures2021temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022temporary = FinbraExpenditures2022[
    FinbraExpenditures2022['Conta'].str.contains('Contratação por Tempo Determinado', case=False, na=False)
]
FinbraExpenditures2022temporarygrouped = FinbraExpenditures2022temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022temporarygrouped = FinbraExpenditures2022temporarygrouped.rename(columns={'Valor': 'MunTempContract2022'})
FinbraExpenditures2022temporarygrouped = FinbraExpenditures2022temporarygrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[40]:


# Hiring for Determined Time Contract

# 2015
FinbraExpenditures2015contractsgrouped = FinbraExpenditures2015temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015contractsgrouped = FinbraExpenditures2015contractsgrouped.rename(columns={'Valor': 'MunContractHiring2015'})
FinbraExpenditures2015contractsgrouped = FinbraExpenditures2015contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2016
FinbraExpenditures2016contractsgrouped = FinbraExpenditures2016temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016contractsgrouped = FinbraExpenditures2016contractsgrouped.rename(columns={'Valor': 'MunContractHiring2016'})
FinbraExpenditures2016contractsgrouped = FinbraExpenditures2016contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017contractsgrouped = FinbraExpenditures2017temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017contractsgrouped = FinbraExpenditures2017contractsgrouped.rename(columns={'Valor': 'MunContractHiring2017'})
FinbraExpenditures2017contractsgrouped = FinbraExpenditures2017contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018contractsgrouped = FinbraExpenditures2018temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018contractsgrouped = FinbraExpenditures2018contractsgrouped.rename(columns={'Valor': 'MunContractHiring2018'})
FinbraExpenditures2018contractsgrouped = FinbraExpenditures2018contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019contractsgrouped = FinbraExpenditures2019temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019contractsgrouped = FinbraExpenditures2019contractsgrouped.rename(columns={'Valor': 'MunContractHiring2019'})
FinbraExpenditures2019contractsgrouped = FinbraExpenditures2019contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020contractsgrouped = FinbraExpenditures2020temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020contractsgrouped = FinbraExpenditures2020contractsgrouped.rename(columns={'Valor': 'MunContractHiring2020'})
FinbraExpenditures2020contractsgrouped = FinbraExpenditures2020contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021contractsgrouped = FinbraExpenditures2021temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021contractsgrouped = FinbraExpenditures2021contractsgrouped.rename(columns={'Valor': 'MunContractHiring2021'})
FinbraExpenditures2021contractsgrouped = FinbraExpenditures2021contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022contractsgrouped = FinbraExpenditures2022temporary.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022contractsgrouped = FinbraExpenditures2022contractsgrouped.rename(columns={'Valor': 'MunContractHiring2022'})
FinbraExpenditures2022contractsgrouped = FinbraExpenditures2022contractsgrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[41]:


# Total personnel expenditures

# 2015
FinbraExpenditures2015totalworkforce = FinbraExpenditures2015[
    FinbraExpenditures2015['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2016
FinbraExpenditures2016totalworkforce = FinbraExpenditures2016[
    FinbraExpenditures2016['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2017
FinbraExpenditures2017totalworkforce = FinbraExpenditures2017[
    FinbraExpenditures2017['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2018
FinbraExpenditures2018totalworkforce = FinbraExpenditures2018[
    FinbraExpenditures2018['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2019
FinbraExpenditures2019totalworkforce = FinbraExpenditures2019[
    FinbraExpenditures2019['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2020
FinbraExpenditures2020totalworkforce = FinbraExpenditures2020[
    FinbraExpenditures2020['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2021
FinbraExpenditures2021totalworkforce = FinbraExpenditures2021[
    FinbraExpenditures2021['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]

# 2022
FinbraExpenditures2022totalworkforce = FinbraExpenditures2022[
    FinbraExpenditures2022['Conta'].str.contains('Pessoal e Encargos Sociais', case=False, na=False)
]


# In[42]:


# Total personnel expenditures

# 2015
FinbraExpenditures2015totalworkforcegrouped = FinbraExpenditures2015totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2015totalworkforcegrouped = FinbraExpenditures2015totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2015'})
FinbraExpenditures2015totalworkforcegrouped = FinbraExpenditures2015totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2016
FinbraExpenditures2016totalworkforcegrouped = FinbraExpenditures2016totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2016totalworkforcegrouped = FinbraExpenditures2016totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2016'})
FinbraExpenditures2016totalworkforcegrouped = FinbraExpenditures2016totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2017
FinbraExpenditures2017totalworkforcegrouped = FinbraExpenditures2017totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2017totalworkforcegrouped = FinbraExpenditures2017totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2017'})
FinbraExpenditures2017totalworkforcegrouped = FinbraExpenditures2017totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2018
FinbraExpenditures2018totalworkforcegrouped = FinbraExpenditures2018totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2018totalworkforcegrouped = FinbraExpenditures2018totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2018'})
FinbraExpenditures2018totalworkforcegrouped = FinbraExpenditures2018totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2019
FinbraExpenditures2019totalworkforcegrouped = FinbraExpenditures2019totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2019totalworkforcegrouped = FinbraExpenditures2019totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2019'})
FinbraExpenditures2019totalworkforcegrouped = FinbraExpenditures2019totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2020
FinbraExpenditures2020totalworkforcegrouped = FinbraExpenditures2020totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2020totalworkforcegrouped = FinbraExpenditures2020totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2020'})
FinbraExpenditures2020totalworkforcegrouped = FinbraExpenditures2020totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2021
FinbraExpenditures2021totalworkforcegrouped = FinbraExpenditures2021totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2021totalworkforcegrouped = FinbraExpenditures2021totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2021'})
FinbraExpenditures2021totalworkforcegrouped = FinbraExpenditures2021totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})

# 2022
FinbraExpenditures2022totalworkforcegrouped = FinbraExpenditures2022totalworkforce.groupby('Cod.IBGE')['Valor'].sum().reset_index()
FinbraExpenditures2022totalworkforcegrouped = FinbraExpenditures2022totalworkforcegrouped.rename(columns={'Valor': 'MunTotalWorkforce2022'})
FinbraExpenditures2022totalworkforcegrouped = FinbraExpenditures2022totalworkforcegrouped.rename(columns={'Cod.IBGE': 'IBGE7'})


# In[53]:


dfs_to_merge = [
    FinbraExpenditures2015filtconsultgrouped, FinbraExpenditures2016filtconsultgrouped,
    FinbraExpenditures2017filtconsultgrouped, FinbraExpenditures2018filtconsultgrouped,
    FinbraExpenditures2019filtconsultgrouped, FinbraExpenditures2020filtconsultgrouped,
    FinbraExpenditures2021filtconsultgrouped, FinbraExpenditures2022filtconsultgrouped,

    FinbraExpenditures2015filtthirdpartgrouped, FinbraExpenditures2016filtthirdpartgrouped,
    FinbraExpenditures2017filtthirdpartgrouped, FinbraExpenditures2018filtthirdpartgrouped,
    FinbraExpenditures2019filtthirdpartgrouped, FinbraExpenditures2020filtthirdpartgrouped,
    FinbraExpenditures2021filtthirdpartgrouped, FinbraExpenditures2022filtthirdpartgrouped,

    FinbraExpenditures2015nonprofitsgrouped, FinbraExpenditures2016nonprofitsgrouped,
    FinbraExpenditures2017nonprofitsgrouped, FinbraExpenditures2018nonprofitsgrouped,
    FinbraExpenditures2019nonprofitsgrouped, FinbraExpenditures2020nonprofitsgrouped,
    FinbraExpenditures2021nonprofitsgrouped, FinbraExpenditures2022nonprofitsgrouped,

    FinbraExpenditures2015contractsgrouped, FinbraExpenditures2016contractsgrouped,
    FinbraExpenditures2017contractsgrouped, FinbraExpenditures2018contractsgrouped,
    FinbraExpenditures2019contractsgrouped, FinbraExpenditures2020contractsgrouped,
    FinbraExpenditures2021contractsgrouped, FinbraExpenditures2022contractsgrouped,

    FinbraExpenditures2015totalworkforcegrouped, FinbraExpenditures2016totalworkforcegrouped,
    FinbraExpenditures2017totalworkforcegrouped, FinbraExpenditures2018totalworkforcegrouped,
    FinbraExpenditures2019totalworkforcegrouped, FinbraExpenditures2020totalworkforcegrouped,
    FinbraExpenditures2021totalworkforcegrouped, FinbraExpenditures2022totalworkforcegrouped
]

# Mescla todos os DataFrames pela coluna IBGE7
FinbraPanel = reduce(lambda left, right: pd.merge(left, right, on='IBGE7', how='outer'), dfs_to_merge)

cols = [c for c in FinbraPanel.columns if c != 'IBGE7']
FinbraPanel[cols] = (FinbraPanel[cols]
                     .round(0)
                     .astype('Int64'))  # no trailing .0, keeps NA

FinbraPanel = FinbraPanel.fillna(0)
cols = [c for c in FinbraPanel.columns if c != 'IBGE7']
FinbraPanel[cols] = FinbraPanel[cols].astype(int)

FinbraPanel = FinbraPanel.clip(lower=0)



# Visualizar as primeiras linhas
print(FinbraPanel.head())


# In[58]:


FinbraPanel.to_excel('FinbraPanel.xlsx', index=False, engine='openpyxl')


# In[103]:


# Total Workforce - RAIS

# 2015to2021
MunTotalWorkforce = pd.read_csv(r'G:\Meu Drive\Doutorado\Disciplinas\Dados\Adm_Publica\RAISadmpubmuntotal2015a2021.csv', 
                                     engine='python', delimiter=';', index_col=False, encoding='latin1')


# In[104]:


MunTotalWorkforce


# In[105]:


MunTotalWorkforce[['UF', 'MUNICIPIO']] = MunTotalWorkforce['Município'].str.split('-', n=1, expand=True)

# 2. Padronizar os nomes: tirar espaços extras e colocar em maiúsculo
MunTotalWorkforce['MUNICIPIO'] = MunTotalWorkforce['MUNICIPIO'].str.strip().str.upper()
IBGE['MUNICIPIO'] = IBGE['MUNICIPIO'].str.strip().str.upper()
IBGE['UF'] = IBGE['UF'].str.strip().str.upper()

# 3. Fazer o merge (de/para) com base em UF e MUNICIPIO
MunTotalWorkforce = MunTotalWorkforce.merge(IBGE[['IBGE7', 'UF', 'MUNICIPIO']], on=['UF', 'MUNICIPIO'], how='left')


withputIBGE7MunTotalWorkforce = MunTotalWorkforce[MunTotalWorkforce['IBGE7'].isna()]
print(f"Número de municípios sem correspondência: {len(withputIBGE7MunTotalWorkforce)}")


# In[106]:


from rapidfuzz import process, fuzz

# Função para buscar o melhor match dentro do mesmo estado
def fuzzy_match_municipio(row, ibge_df, threshold=90):
   estado = row['UF']
   nome = row['MUNICIPIO']
   
   # Filtra somente os municípios do mesmo estado
   candidatos = ibge_df[ibge_df['UF'] == estado]
   
   # Aplica fuzzy matching
   melhor_match = process.extractOne(
       nome,
       candidatos['MUNICIPIO'],
       scorer=fuzz.token_sort_ratio
   )
   
   if melhor_match and melhor_match[1] >= threshold:
       # Retorna o código IBGE correspondente ao match
       return candidatos[candidatos['MUNICIPIO'] == melhor_match[0]]['IBGE7'].values[0]
   else:
       return None

# Aplica fuzzy matching apenas nos que estão com CodIBGE faltando
mask = MunTotalWorkforce['IBGE7'].isna()
MunTotalWorkforce.loc[mask, 'IBGE7'] = MunTotalWorkforce[mask].apply(lambda row: fuzzy_match_municipio(row, IBGE), axis=1)

# Verifica novamente quantos ainda ficaram sem correspondência
sem_correspondencia_finalMunTotalWorkforce = MunTotalWorkforce[MunTotalWorkforce['IBGE7'].isna()]
print(f"Número de municípios ainda sem correspondência após fuzzy matching: {len(sem_correspondencia_finalMunTotalWorkforce)}")


# In[107]:


# Dicionário com correspondências manualmente definidas
correspondencias_ibge7 = {
    'RO-NOVA BRASILANDIA D OESTE': 1100148,
    'RO-SANTA LUZIA D OESTE': 1100296,
    'PA-PAU D ARCO': 1505551,
    'TO-FORTALEZA DO TABOCAO': 1708254,
    'TO-PAU D ARCO': 1716307,
    'MA-OLHO D AGUA DAS CUNHAS': 2107407,
    'PI-BARRA D ALCANTARA': 2201176,
    'RN-AUGUSTO SEVERO': 2401305,
    'RN-LAGOA D ANTA': 2406205,
    'RN-OLHO-D AGUA DO BORGES': 2408409,
    'PB-MAE D AGUA': 2508703,
    'PB-OLHO D AGUA': 2705804,
    'AL-OLHO D AGUA DO CASADO': 2705804,
    'AL-OLHO D AGUA GRANDE': 2705903,
    'AL-TANQUE D ARCA': 2709004,
    'BA-DIAS D AVILA': 2910057,
    'MG-OLHOS-D AGUA': 3145455,
    'MG-PINGO-D AGUA': 3150539,
    'SP-ESTRELA D OESTE': 3515202,
    'SP-FLORINIA': 3516101,
    'SP-GUARANI D OESTE': 3518008,
    'PR-DIAMANTE D OESTE': 4107157,
    'PR-SAO JORGE D OESTE': 4125209,
    'SC-HERVAL D OESTE': 4206702,
    'RS-SANT ANA DO LIVRAMENTO': 4317103,
    'MT-FIGUEIROPOLIS D OESTE': 5103809,
    'MT-LAMBARI D OESTE': 5105234,
    'MT-MIRASSOL D OESTE': 5105622,
    'MT-POXOREO': 5107008,
    'GO-SITIO D ABADIA': 5220702,
    'RO-ALTA FLORESTA D OESTE': 1100015,
    'RO-ESPIGAO D OESTE': 1100098,
    'RO-JI-PARANA': 1100122,
    'RO-MACHADINHO D OESTE': 1100130,
    'RO-ALVORADA D OESTE': 1100346,
    'RO-SAO FELIPE D OESTE': 1101484,
    'SC-ROMELANDIA': 1200013,
    'SC-SANTA ROSA DO SUL': 1200435,
    'PA-IGARAPE-ACU': 1503200,
    'PA-IGARAPE-MIRI': 1503309,
    'PA-PEIXE-BOI': 1505601,
    'PA-TOME-ACU': 1508001,
    'MA-APICUM-ACU': 2100832,
    'MA-CONCEICAO DO LAGO-ACU': 2103554,
    'MA-OLINDA NOVA DO MARANHAO': 2107357,
    'MA-PINDARE-MIRIM': 2108504,
    'BA-SANTA INES': 2109908,
    'MG-SAO JOAO DO PARAISO': 2111052,
    'PI-OLHO D AGUA DO PIAUI': 2207108,
    'PI-PAU D ARCO DO PIAUI': 2207793,
    'RN-CEARA-MIRIM': 2402600,
    'RN-GOVERNADOR DIX-SEPT ROSADO': 2404309,
    'RN-VENHA-VER': 2414753,
    'PB-OLHO D AGUA': 2510402,
    'PE-BELEM DE SAO FRANCISCO': 2601607,
    'PE-LAGOA DO ITAENGA': 2608503,
    'AL-OLHO D AGUA DAS FLORES': 2705705,
    'SE-AMPARO DE SAO FRANCISCO': 2800100,
    'SE-ITAPORANGA D AJUDA': 2803203,
    'BA-MUQUEM DE SAO FRANCISCO': 2922250,
    'BA-SANTA TERESINHA': 2928505,
    'BA-XIQUE-XIQUE': 2933604,
    'MG-DONA EUSEBIA': 3122900,
    'MG-GUARDA-MOR': 3128600,
    'MG-PASSA-VINTE': 3147808,
    'MG-SAO THOME DAS LETRAS': 3165206,
    'MG-SAPUCAI-MIRIM': 3165404,
    'MG-SEM-PEIXE': 3165560,
    'RJ-VARRE-SAI': 3306156,
    'RS-ALTO ALEGRE': 3501103,
    'SP-APARECIDA D OESTE': 3502606,
    'SP-ARCO-IRIS': 3503356,
    'SP-BIRITIBA-MIRIM': 3506607,
    'PI-BOCAINA': 3506805,
    'SP-NOVA CASTILHO': 3511003,
    'SP-EMBU-GUACU': 3515103,
    'SP-MARINOPOLIS': 3528908,
    'SP-PALMEIRA D OESTE': 3535200,
    'SP-PARIQUERA-ACU': 3536208,
    'SP-SANTA BARBARA D OESTE': 3545803,
    'SP-SANTA CLARA D OESTE': 3546108,
    'SP-SANTA RITA D OESTE': 3547403,
    'SP-SAO LUIS DO PARAITINGA': 3550001,
    'PR-ITAPEJARA D OESTE': 4111209,
    'PR-PEROLA D OESTE': 4119004,
    'PR-RANCHO ALEGRE D OESTE': 4121356,
    'SC-GRAO PARA': 4206108,
    'RS-ENTRE-IJUIS': 4306932,
    'RS-NAO-ME-TOQUE': 4312658,
    'RS-XANGRI-LA': 4323804,
    'MT-CONQUISTA D OESTE': 5103361,
    'GO-SAO JOAO D ALIANCA': 5220009,
    'RS - PINTO BANDEIRA': 4314548
}


# Padronize a coluna de chave no df
MunTotalWorkforce['Municipio'] = MunTotalWorkforce['Município'].str.strip().str.upper()

# Cria uma Series com os códigos novos apenas para os municípios mapeados
novos_codigos = MunTotalWorkforce['Município'].map(correspondencias_ibge7)

# Preenche apenas onde IBGE7 estiver ausente
MunTotalWorkforce['IBGE7'] = MunTotalWorkforce['IBGE7'].fillna(novos_codigos)


sem_correspondencia_final2MunTotalWorkforce = MunTotalWorkforce[MunTotalWorkforce['IBGE7'].isna()]
print(f"Número de municípios ainda sem correspondência após fuzzy matching: {len(sem_correspondencia_final2MunTotalWorkforce)}")


# In[108]:


MunTotalWorkforce = MunTotalWorkforce.apply(pd.to_numeric, errors='coerce').astype('Int64')
MunTotalWorkforce = MunTotalWorkforce.drop(columns=['MUNICIPIO', 'UF','Municipio','Município'], errors='ignore')


# In[109]:


MunTotalWorkforce


# In[110]:


Paperbureucracyxx= pd.merge(IBGE, FinbraPanel , how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[111]:


PaperbureucracyxXx= pd.merge(Paperbureucracyxx, MunTotalWorkforce , how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[112]:


PaperbureucracyxXx 


# In[113]:


PaperbureucracyxXx.to_excel('PaperbureucracyxXx.xlsx', index=False, engine='openpyxl')


# # Creating dataset

# In[146]:


# Standardize column formatting
IBGE['IBGE'] = IBGE['IBGE'].astype(int) 
 

# Renomear a coluna "IBGE7" para "Codigo_IBGE"
Candidates2012_grouped.rename(columns={"IBGE_x": "IBGE"}, inplace=True)

Candidates2012_grouped['IBGE'] = Candidates2012_grouped['IBGE'].astype(int) 
# Exibir as primeiras linhas para verificar a mudança
df.head()


# Perform the merge
Paperbureucracy1 = pd.merge(IBGE, Candidates2012_grouped, how='left', on=['IBGE'])


# In[147]:


Paperbureucracy1


# In[148]:


# Standardize column formatting
Candidates2016_grouped['IBGE'] = (
    pd.to_numeric(Candidates2016_grouped['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy2 = pd.merge(Paperbureucracy1, Candidates2016_grouped,how='left', on=['IBGE'])


# In[149]:


Paperbureucracy2


# In[150]:


# Standardize column formatting
Candidates2020_grouped['IBGE'] = (
    pd.to_numeric(Candidates2020_grouped['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy2 = Paperbureucracy2.drop(columns=[col for col in Paperbureucracy2.columns if 'CHAVE_UF_MUNICIPIO' in col])

Paperbureucracy2 = Paperbureucracy2.drop(columns=[col for col in Paperbureucracy2.columns if 'UF_' in col])

Paperbureucracy2 = Paperbureucracy2.drop(columns=[col for col in Paperbureucracy2.columns if 'MUNICIPIO_' in col])

Paperbureucracy3 = pd.merge(Paperbureucracy2, Candidates2020_grouped,how='left', on=['IBGE'])


# In[151]:


Paperbureucracy3


# In[152]:


# Standardize column formatting
NEP2012_nep['IBGE'] = (
    pd.to_numeric(NEP2012_nep['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy4 = pd.merge(Paperbureucracy3, NEP2012_nep,how='left', on=['IBGE'])


# In[153]:


Paperbureucracy4


# In[154]:


# Standardize column formatting
NEP2016_nep['IBGE'] = (
    pd.to_numeric(NEP2016_nep['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


NEP2016_nep = NEP2016_nep.drop(columns=['MUNICIPIO', 'UF','CHAVE_UF_MUNICIPIO'], errors='ignore')


Paperbureucracy5 = pd.merge(Paperbureucracy4, NEP2016_nep,how='left', on=['IBGE'])


# In[155]:


# Standardize column formatting
NEP2020_nep['IBGE'] = (
    pd.to_numeric(NEP2020_nep['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)

NEP2020_nep = NEP2020_nep.drop(columns=['MUNICIPIO', 'UF','CHAVE_UF_MUNICIPIO'], errors='ignore')

Paperbureucracy6 = pd.merge(Paperbureucracy5, NEP2020_nep,how='left', on=['IBGE'])


# In[156]:


Paperbureucracy6


# In[157]:


# Standardize column formatting
Reelection2012['IBGE'] = (
    pd.to_numeric(Reelection2012['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy6A = pd.merge(Paperbureucracy6, Reelection2012,how='left', on=['IBGE'])


# In[158]:


Paperbureucracy6A


# In[159]:


# Standardize column formatting
Reelection2016['IBGE'] = (
    pd.to_numeric(Reelection2020['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy6B = pd.merge(Paperbureucracy6A, Reelection2016,how='left', on=['IBGE'])


# In[160]:


# Standardize column formatting
Reelection2020['IBGE'] = (
    pd.to_numeric(Reelection2020['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)


Paperbureucracy6C = pd.merge(Paperbureucracy6B, Reelection2020,how='left', on=['IBGE'])


# In[161]:


# Standardize column formatting
porkbarrel_pivoted['IBGE'] = (
    pd.to_numeric(porkbarrel_pivoted['IBGE'], errors='coerce')  # Converte para numérico, trata erros
    .dropna()  # Remove valores NaN antes da conversão
    .astype('int64')  # Converte para inteiro
)

columns_to_convert = [
    'PorkPaid_2015', 'PorkPaid_2016', 'PorkPaid_2017', 'PorkPaid_2018', 'PorkPaid_2019', 'PorkPaid_2020', 
    'PorkPaid_2021', 'PorkPaid_2022', 'PorkPaid_2023', 'PorkPaid_2024', 'PorkPaidMun_2015', 'PorkPaidMun_2016', 
    'PorkPaidMun_2017', 'PorkPaidMun_2018', 'PorkPaidMun_2019', 'PorkPaidMun_2020', 'PorkPaidMun_2021', 
    'PorkPaidMun_2022', 'PorkPaidMun_2023', 'PorkPaidMun_2024', 'Reelected2012_2015', 'Reelected2012_2016', 
    'Reelected2012_2017', 'Reelected2012_2018', 'Reelected2012_2019', 'Reelected2012_2020', 'Reelected2012_2021', 
    'Reelected2012_2022', 'Reelected2012_2023', 'Reelected2012_2024', 'Reelected2016_2015', 'Reelected2016_2016', 
    'Reelected2016_2017', 'Reelected2016_2018', 'Reelected2016_2019', 'Reelected2016_2020', 'Reelected2016_2021', 
    'Reelected2016_2022', 'Reelected2016_2023', 'Reelected2016_2024', 'Reelected2020_2015', 'Reelected2020_2016', 
    'Reelected2020_2017', 'Reelected2020_2018', 'Reelected2020_2019', 'Reelected2020_2020', 'Reelected2020_2021', 
    'Reelected2020_2022', 'Reelected2020_2023', 'Reelected2020_2024', 'NumberAmmendments_2015', 'NumberAmmendments_2016', 
    'NumberAmmendments_2017', 'NumberAmmendments_2018', 'NumberAmmendments_2019', 'NumberAmmendments_2020', 
    'NumberAmmendments_2021', 'NumberAmmendments_2022', 'NumberAmmendments_2023', 'NumberAmmendments_2024', 
    'Partisanship_2015', 'Partisanship_2016', 'Partisanship_2017', 'Partisanship_2018', 'Partisanship_2019', 
    'Partisanship_2020', 'Partisanship_2021', 'Partisanship_2022', 'Partisanship_2023', 'Partisanship_2024', 
    'PartisanshipValue_2015', 'PartisanshipValue_2016', 'PartisanshipValue_2017', 'PartisanshipValue_2018', 
    'PartisanshipValue_2019', 'PartisanshipValue_2020', 'PartisanshipValue_2021', 'PartisanshipValue_2022', 
    'PartisanshipValue_2023', 'PartisanshipValue_2024', 'PartisanshipValueMun_2015', 'PartisanshipValueMun_2016', 
    'PartisanshipValueMun_2017', 'PartisanshipValueMun_2018', 'PartisanshipValueMun_2019', 'PartisanshipValueMun_2020', 
    'PartisanshipValueMun_2021', 'PartisanshipValueMun_2022', 'PartisanshipValueMun_2023', 'PartisanshipValueMun_2024'
]

# Ensure the selected columns exist in the dataframe
columns_to_convert = [col for col in columns_to_convert if col in porkbarrel_pivoted.columns]

# Convert the columns to integer type safely
porkbarrel_pivoted[columns_to_convert] = porkbarrel_pivoted[columns_to_convert].apply(pd.to_numeric, errors='coerce').astype('Int64')


Paperbureucracy7 = pd.merge(Paperbureucracy6C, porkbarrel_pivoted, how='left',  on=['IBGE'])


# In[162]:


Paperbureucracy7


# In[14]:


Paperbureucracy80 = RH2011


# In[15]:


Paperbureucracy81 = pd.merge(Paperbureucracy80, RH2012, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[16]:


Paperbureucracy8 = pd.merge(Paperbureucracy81, RH2013, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[22]:


Paperbureucracy9 = pd.merge(Paperbureucracy8, RH2014, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[23]:


Paperbureucracy101 = pd.merge(Paperbureucracy9, RH2015, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[24]:


Paperbureucracy10 = pd.merge(Paperbureucracy101, RH2016, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[25]:


Paperbureucracy12 = pd.merge(Paperbureucracy10, RH2017, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[26]:


Paperbureucracy13 = pd.merge(Paperbureucracy12, RH2018, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[27]:


Paperbureucracy14 = pd.merge(Paperbureucracy13, RH2019, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[28]:


Paperbureucracy14


# In[29]:


Paperbureucracy15 = pd.merge(Paperbureucracy14, RH2020, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[30]:


Paperbureucracy16 = pd.merge(Paperbureucracy15, RH2021, how='left', left_on=['Municipio'], right_on=['Municipio'])


# In[31]:


Paperbureucracy16


# In[48]:


#Adjusting key


Paperbureucracy16[['UF', 'MUNICIPIO']] = Paperbureucracy16['Municipio'].str.split('-', n=1, expand=True)

# 2. Padronizar os nomes: tirar espaços extras e colocar em maiúsculo
Paperbureucracy16['MUNICIPIO'] = Paperbureucracy16['MUNICIPIO'].str.strip().str.upper()
IBGE['MUNICIPIO'] = IBGE['MUNICIPIO'].str.strip().str.upper()
IBGE['UF'] = IBGE['UF'].str.strip().str.upper()

# 3. Fazer o merge (de/para) com base em UF e MUNICIPIO
Paperbureucracy16 = Paperbureucracy16.merge(IBGE[['IBGE7', 'UF', 'MUNICIPIO']], on=['UF', 'MUNICIPIO'], how='left')


withputIBGE7 = Paperbureucracy16[Paperbureucracy16['IBGE7'].isna()]
print(f"Número de municípios sem correspondência: {len(withputIBGE7)}")


# In[49]:


from rapidfuzz import process, fuzz

# Função para buscar o melhor match dentro do mesmo estado
def fuzzy_match_municipio(row, ibge_df, threshold=90):
   estado = row['UF']
   nome = row['MUNICIPIO']
   
   # Filtra somente os municípios do mesmo estado
   candidatos = ibge_df[ibge_df['UF'] == estado]
   
   # Aplica fuzzy matching
   melhor_match = process.extractOne(
       nome,
       candidatos['MUNICIPIO'],
       scorer=fuzz.token_sort_ratio
   )
   
   if melhor_match and melhor_match[1] >= threshold:
       # Retorna o código IBGE correspondente ao match
       return candidatos[candidatos['MUNICIPIO'] == melhor_match[0]]['IBGE7'].values[0]
   else:
       return None

# Aplica fuzzy matching apenas nos que estão com CodIBGE faltando
mask = Paperbureucracy16['IBGE7'].isna()
Paperbureucracy16.loc[mask, 'IBGE7'] = Paperbureucracy16[mask].apply(lambda row: fuzzy_match_municipio(row, IBGE), axis=1)

# Verifica novamente quantos ainda ficaram sem correspondência
sem_correspondencia_final = Paperbureucracy16[Paperbureucracy16['IBGE7'].isna()]
print(f"Número de municípios ainda sem correspondência após fuzzy matching: {len(sem_correspondencia_final)}")


# In[50]:


Paperbureucracy16


# In[51]:


# Dicionário com correspondências manualmente definidas
correspondencias_ibge7 = {
    'RO-NOVA BRASILANDIA D OESTE': 1100148,
    'RO-SANTA LUZIA D OESTE': 1100296,
    'PA-PAU D ARCO': 1505551,
    'TO-FORTALEZA DO TABOCAO': 1708254,
    'TO-PAU D ARCO': 1716307,
    'MA-OLHO D AGUA DAS CUNHAS': 2107407,
    'PI-BARRA D ALCANTARA': 2201176,
    'RN-AUGUSTO SEVERO': 2401305,
    'RN-LAGOA D ANTA': 2406205,
    'RN-OLHO-D AGUA DO BORGES': 2408409,
    'PB-MAE D AGUA': 2508703,
    'PB-OLHO D AGUA': 2705804,
    'AL-OLHO D AGUA DO CASADO': 2705804,
    'AL-OLHO D AGUA GRANDE': 2705903,
    'AL-TANQUE D ARCA': 2709004,
    'BA-DIAS D AVILA': 2910057,
    'MG-OLHOS-D AGUA': 3145455,
    'MG-PINGO-D AGUA': 3150539,
    'SP-ESTRELA D OESTE': 3515202,
    'SP-FLORINIA': 3516101,
    'SP-GUARANI D OESTE': 3518008,
    'PR-DIAMANTE D OESTE': 4107157,
    'PR-SAO JORGE D OESTE': 4125209,
    'SC-HERVAL D OESTE': 4206702,
    'RS-SANT ANA DO LIVRAMENTO': 4317103,
    'MT-FIGUEIROPOLIS D OESTE': 5103809,
    'MT-LAMBARI D OESTE': 5105234,
    'MT-MIRASSOL D OESTE': 5105622,
    'MT-POXOREO': 5107008,
    'GO-SITIO D ABADIA': 5220702,
    'RO-ALTA FLORESTA D OESTE': 1100015,
    'RO-ESPIGAO D OESTE': 1100098,
    'RO-JI-PARANA': 1100122,
    'RO-MACHADINHO D OESTE': 1100130,
    'RO-ALVORADA D OESTE': 1100346,
    'RO-SAO FELIPE D OESTE': 1101484,
    'SC-ROMELANDIA': 1200013,
    'SC-SANTA ROSA DO SUL': 1200435,
    'PA-IGARAPE-ACU': 1503200,
    'PA-IGARAPE-MIRI': 1503309,
    'PA-PEIXE-BOI': 1505601,
    'PA-TOME-ACU': 1508001,
    'MA-APICUM-ACU': 2100832,
    'MA-CONCEICAO DO LAGO-ACU': 2103554,
    'MA-OLINDA NOVA DO MARANHAO': 2107357,
    'MA-PINDARE-MIRIM': 2108504,
    'BA-SANTA INES': 2109908,
    'MG-SAO JOAO DO PARAISO': 2111052,
    'PI-OLHO D AGUA DO PIAUI': 2207108,
    'PI-PAU D ARCO DO PIAUI': 2207793,
    'RN-CEARA-MIRIM': 2402600,
    'RN-GOVERNADOR DIX-SEPT ROSADO': 2404309,
    'RN-VENHA-VER': 2414753,
    'PB-OLHO D AGUA': 2510402,
    'PE-BELEM DE SAO FRANCISCO': 2601607,
    'PE-LAGOA DO ITAENGA': 2608503,
    'AL-OLHO D AGUA DAS FLORES': 2705705,
    'SE-AMPARO DE SAO FRANCISCO': 2800100,
    'SE-ITAPORANGA D AJUDA': 2803203,
    'BA-MUQUEM DE SAO FRANCISCO': 2922250,
    'BA-SANTA TERESINHA': 2928505,
    'BA-XIQUE-XIQUE': 2933604,
    'MG-DONA EUSEBIA': 3122900,
    'MG-GUARDA-MOR': 3128600,
    'MG-PASSA-VINTE': 3147808,
    'MG-SAO THOME DAS LETRAS': 3165206,
    'MG-SAPUCAI-MIRIM': 3165404,
    'MG-SEM-PEIXE': 3165560,
    'RJ-VARRE-SAI': 3306156,
    'RS-ALTO ALEGRE': 3501103,
    'SP-APARECIDA D OESTE': 3502606,
    'SP-ARCO-IRIS': 3503356,
    'SP-BIRITIBA-MIRIM': 3506607,
    'PI-BOCAINA': 3506805,
    'SP-NOVA CASTILHO': 3511003,
    'SP-EMBU-GUACU': 3515103,
    'SP-MARINOPOLIS': 3528908,
    'SP-PALMEIRA D OESTE': 3535200,
    'SP-PARIQUERA-ACU': 3536208,
    'SP-SANTA BARBARA D OESTE': 3545803,
    'SP-SANTA CLARA D OESTE': 3546108,
    'SP-SANTA RITA D OESTE': 3547403,
    'SP-SAO LUIS DO PARAITINGA': 3550001,
    'PR-ITAPEJARA D OESTE': 4111209,
    'PR-PEROLA D OESTE': 4119004,
    'PR-RANCHO ALEGRE D OESTE': 4121356,
    'SC-GRAO PARA': 4206108,
    'RS-ENTRE-IJUIS': 4306932,
    'RS-NAO-ME-TOQUE': 4312658,
    'RS-XANGRI-LA': 4323804,
    'MT-CONQUISTA D OESTE': 5103361,
    'GO-SAO JOAO D ALIANCA': 5220009
}


# Padronize a coluna de chave no df
Paperbureucracy16['Municipio'] = Paperbureucracy16['Municipio'].str.strip().str.upper()

# Cria uma Series com os códigos novos apenas para os municípios mapeados
novos_codigos = Paperbureucracy16['Municipio'].map(correspondencias_ibge7)

# Preenche apenas onde IBGE7 estiver ausente
Paperbureucracy16['IBGE7'] = Paperbureucracy16['IBGE7'].fillna(novos_codigos)


sem_correspondencia_final2 = Paperbureucracy16[Paperbureucracy16['IBGE7'].isna()]
print(f"Número de municípios ainda sem correspondência após fuzzy matching: {len(sem_correspondencia_final2)}")


# In[52]:


Paperbureucracy16 = Paperbureucracy16.apply(pd.to_numeric, errors='coerce').astype('Int64')
Paperbureucracy16 = Paperbureucracy16.drop(columns=['MUNICIPIO', 'UF','Municipio'], errors='ignore')


# In[53]:


Paperbureucracy16


# In[54]:


IBGE['IBGE7'] = IBGE['IBGE7'].astype(str)
Paperbureucracy16['IBGE7'] = Paperbureucracy16['IBGE7'].astype(str)
base = pd.merge(IBGE, Paperbureucracy16, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[55]:


base.to_excel("base.xlsx", index=False)


# In[234]:


Paperbureucracy16


# In[ ]:


Paperbureucracy166= pd.merge(Paperbureucracy7, Paperbureucracy16, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[175]:


Electorate = Electorate.drop(columns=['MUNICIPIO', 'UF','CHAVE_UF_MUNICIPIO'], errors='ignore')

Paperbureucracy17 = pd.merge(Paperbureucracy166, Electorate, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[176]:


Paperbureucracy18 = pd.merge(Paperbureucracy17, Eco2015, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[177]:


Paperbureucracy19 = pd.merge(Paperbureucracy18, Eco2016, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[178]:


Paperbureucracy20 = pd.merge(Paperbureucracy19, Eco2017, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[179]:


Paperbureucracy21 = pd.merge(Paperbureucracy20, Eco2018, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[180]:


Paperbureucracy22 = pd.merge(Paperbureucracy21, Eco2019, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[181]:


Paperbureucracy23 = pd.merge(Paperbureucracy22, Eco2020, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[182]:


Paperbureucracy24 = pd.merge(Paperbureucracy23, Eco2021, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[183]:


Paperbureucracy24


# In[184]:


Paperbureucracy25 = pd.merge(Paperbureucracy24, Populacao2012a2021, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[185]:


Paperbureucracy26 = pd.merge(Paperbureucracy25, Cadunico, how='left', left_on=['IBGE'], right_on=['IBGE'])


# In[186]:


Paperbureucracy28 = pd.merge(Paperbureucracy26, Finbragrouped2013, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[187]:


Paperbureucracy29 = pd.merge(Paperbureucracy28, Finbragrouped2014, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[188]:


Paperbureucracy29


# In[189]:


Paperbureucracy30 = pd.merge(Paperbureucracy29, Finbragrouped2015, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[190]:


Paperbureucracy30


# In[191]:


Paperbureucracy31 = pd.merge(Paperbureucracy30, Finbragrouped2016, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[192]:


Paperbureucracy32 = pd.merge(Paperbureucracy31, Finbragrouped2017, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[193]:


Paperbureucracy33 = pd.merge(Paperbureucracy32, Finbragrouped2018, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[194]:


Paperbureucracy34 = pd.merge(Paperbureucracy33,Finbragrouped2019, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[195]:


Paperbureucracy35 = pd.merge(Paperbureucracy34, Finbragrouped2020, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[196]:


Paperbureucracy36 = pd.merge(Paperbureucracy35, Finbragrouped2021, how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[197]:


columns_to_convert2 = [
    'MunRevenue2013','MunRevenue2014', 'MunRevenue2015','MunRevenue2016', 'MunRevenue2017','MunRevenue2018', 
    'MunRevenue2019','MunRevenue2020', 'MunRevenue2021',
]

# Ensure the selected columns exist in the dataframe
columns_to_convert2 = [col for col in columns_to_convert if col in Paperbureucracy36.columns]

# Convert the columns to integer type safely
Paperbureucracy36[columns_to_convert2] = Paperbureucracy36[columns_to_convert2].apply(pd.to_numeric, errors='coerce').astype('Int64')


# In[198]:


Paperbureucracy36


# In[199]:


Paperbureucracy36 = Paperbureucracy36.drop(columns=[col for col in Paperbureucracy36.columns if 'UF' in col])

Paperbureucracy36 = Paperbureucracy36.drop(columns=[col for col in Paperbureucracy36.columns if 'MUNICIPIO' in col])

Paperbureucracy36 = Paperbureucracy36.drop(columns=[col for col in Paperbureucracy36.columns if 'CHAVE_UF_MUNICIPIO' in col])


# In[200]:


# Identify problematic columns in Paperbureucracy36
problematic_columns = Paperbureucracy36.columns[
    Paperbureucracy36.applymap(lambda x: isinstance(x, str)).any()
]

# Inspect non-numeric values in these columns
non_numeric_values = {}
for col in problematic_columns:
    non_numeric_values[col] = Paperbureucracy36[col].unique()

# Display the problematic columns and their non-numeric values
problematic_columns, non_numeric_values


# In[201]:


import numpy as np
import pandas as pd

# Convert columns to numeric first to avoid errors
numeric_columns = [
    'CareerPolParticipation2012', 'CareerPolParticipation2016',
    'NEP_Golosov2012', 'NEP_Golosov2016', 'NEP_Golosov2020'
]

for col in numeric_columns:
    Paperbureucracy36[col] = pd.to_numeric(Paperbureucracy36[col], errors='coerce')

# Remove infinite values
for col in numeric_columns:
    Paperbureucracy36[col] = Paperbureucracy36[col].replace([np.inf, -np.inf], np.nan)

# Ensure large numbers are not displayed in scientific notation and handle NaN values
for col in numeric_columns:
    Paperbureucracy36[col] = Paperbureucracy36[col].apply(
        lambda x: f"{x:.0f}" if pd.notnull(x) and np.isfinite(x) and x == int(x) else (f"{x:.2f}" if pd.notnull(x) and np.isfinite(x) else "")
    )
 


# In[48]:


Paperbureucracy37= pd.merge(Paperbureucracy36, FinbraPanel , how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[ ]:


Paperbureucracy38= pd.merge(Paperbureucracy37, MunTotalWorkforce , how='left', left_on=['IBGE7'], right_on=['IBGE7'])


# In[ ]:


Paperbureucracy38.to_excel('Paperbureucracy38.xlsx', index=False)

