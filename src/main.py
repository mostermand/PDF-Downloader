import pandas as pd
#import requests
import tomllib as toml
import os.path as path

import aiohttp
import asyncio

###open configuration
###read variables
###open excel file
###read columns of excel file

#attempt download from first column fallback to second column
#write status of process
#write what is being done to the log
#write errors to console and error file

def excel_readcolumns(excel_config):
    df = pd.read_excel(excel_config["file_name"], sheet_name=excel_config["sheet_n"], index_col=excel_config["index_column"])
    columns = df[[excel_config["main_column_name"], excel_config["backup_column_name"]]].fillna('')
    return columns
    
def download_chunk(chunk):
    for index, row in chunk.iterrows():
        if row.iloc[0].startswith("http://") or row.iloc[0].startswith("https://"):
            main_request = requests.get(row.iloc[0], verify=False) #Disable TLS verification, potential security problem
            if main_request.status_code == 200 and main_request.headers["content-type"].startswith("application/pdf"):
                with open("rapporter/"+index+".pdf", "wb") as pdf:
                    pdf.write(main_request.content)
            else:
                #other status codes or not pdf
                backup_request = requests.get(row.iloc[1], verify=False) #Disable TLS verification, potential security problem
                if backup_request.status_code == 200 and backup_request.headers["content-type"].startswith("application/pdf"):
                    with open(index, "wb") as pdf:
                        pdf.write(backup_request.content)
        else:
            #other protocol scheme: probably file://
            pass

async def download_columns(columns, net_config):
    chunk_size = int(1 + len(columns) / net_config["parallel"])
    chunks = [columns.iloc[(i*chunk_size):min(((i+1)*chunk_size),len(columns))] for i in range(net_config["parallel"])]
    await asyncio.gather(*chunks)

def main():
    with open("konfiguration.toml", "rb") as config_file:
        configuration = toml.load(config_file)
    excel_config = configuration["excel"]
    net_config = configuration["net"]
    #TODO: don't open excel file every time and check last modified to know if opening excel file is necessary.
    if path.getmtime(excel_config["file_name"]) < path.getmtime(excel_config["file_name"]):
        pass
    columns = excel_readcolumns(excel_config)
    asyncio.run(download_columns(columns, net_config))

    

if __name__ == "__main__":
    main()