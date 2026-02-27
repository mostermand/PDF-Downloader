import pandas as pd
#import requests
import tomllib as toml
import os.path as path

import aiohttp
import aiofiles
import asyncio

#attempt download from first column fallback to second column
#write status of process
#write what is being done to the log
#write errors to console and error file

def excel_readcolumns(excel_config):
    df = pd.read_excel(excel_config["file_name"], sheet_name=excel_config["sheet_n"], index_col=excel_config["index_column"])
    columns = df[[excel_config["main_column_name"], excel_config["backup_column_name"]]].fillna('')
    return columns
    
async def download_chunk(chunk, session, log_file):
    log_tasks = []
    for _, (index, row) in zip(range(10), chunk.iterrows()):
        if not (row.iloc[0].startswith("http://") or row.iloc[0].startswith("https://")):
            #other protocol scheme: probably file://
            log_tasks.append(asyncio.create_task(log_file.write(f"{row.iloc[0]}: Protocol not recognized, not downloading!\n")))
            continue
        #main_request = requests.get(row.iloc[0], verify=False) #Disable TLS verification, potential security problem
        async with session.get(row.iloc[0], ssl=False) as main_request:
            if main_request.status == 200 and main_request.headers["content-type"].startswith("application/pdf"):
                with open("rapporter/"+index+".pdf", "wb") as pdf:
                    pdf.write(await main_request.read())
                    log_tasks.append(asyncio.create_task(log_file.write(f"{row.iloc[0]}: OK\n")))
            elif row.iloc[1].startswith("http://") or row.iloc[1].startswith("https://"):
                #other status codes or not pdf
                async with session.get(row.iloc[1], ssl=False) as backup_request:  #Disable TLS verification, potential security problem
                    if backup_request.status == 200 and backup_request.headers["content-type"].startswith("application/pdf"):
                        with open("rapporter/"+index+".pdf", "wb") as pdf:
                            pdf.write(await backup_request.read())
                            log_tasks.append(asyncio.create_task(log_file.write(f"{row.iloc[0]}: OK\n")))
    await asyncio.wait(log_tasks)

async def download_columns(columns, net_config):
    async with aiohttp.ClientSession() as session, aiofiles.open(net_config["log_file"], "w") as log_file:
        chunk_size = int(1 + len(columns) / net_config["parallel"])
        chunks = [download_chunk(columns.iloc[(i*chunk_size):min(((i+1)*chunk_size),len(columns))], session, log_file) for i in range(net_config["parallel"])]
        await asyncio.gather(*chunks)

def main():
    configuration_filename = "konfiguration.toml"
    try:
        with open(configuration_filename, "rb") as config_file:
            configuration = toml.load(config_file)
    except IOError as e:
        print(f"Failed to open file: {configuration_filename}")
    excel_config = configuration["excel"]
    net_config = configuration["net"]
    #TODO: don't open excel file every time and check last modified to know if opening excel file is necessary.
    if path.getmtime(excel_config["file_name"]) < path.getmtime(excel_config["file_name"]):
        pass
    try:
        columns = excel_readcolumns(excel_config)
    except IOError as e:
        print(f"Failed to open file: {excel_config["file_name"]}, as it was written in {config_file}")
    asyncio.run(download_columns(columns, net_config))

    

if __name__ == "__main__":
    main()