import pandas as pd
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

async def download_url(filepath, url, session, log_file, error_file):
    try:
        async with session.get(url, ssl=False) as request: #Disable TLS verification, potential security problem
            if request.status == 200 and request.headers["content-type"].startswith("application/pdf"):
                try:
                    async with aiofiles.open(filepath, "xb") as pdf:
                        await pdf.write(content)
                        await log_file.write(f"{filepath}: OK!\n")
                except FileExistsError as e:
                    await log_file.write(f"{filepath}: Already exists!\n")
            else:
                error_string = f"{filepath}: The status code was {request.status} and Content-Type: {request.headers["content-type"]}"
                print(error_string)
                await error_file.write(error_string)
    except aiohttp.ClientConnectorDNSError as e:
        exception_name = f"{filepath}: {type(e).__name__}\n"
        print(exception_name)
        await error_file.write(exception_name)
    except Exception as e:
        exception_name = f"{filepath}: {type(e).__name__}\n"
        print(exception_name)
        await error_file.write(exception_name)


async def download_chunk(chunk, session, log_file, error_file):
    try:
        async with asyncio.TaskGroup() as tg:
            for _, (index, row) in zip(range(10), chunk.iterrows()):
                filepath = "rapporter/"+index+".pdf"
                main_url = row.iloc[0]
                backup_url = row.iloc[1]
                try:
                    if main_url.startswith("http://") or main_url.startswith("https://"):
                        tg.create_task(download_url(filepath, main_url, session, log_file, error_file))
                    elif backup_url.startswith("http://") or backup_url.startswith("https://"):
                        #other status codes or not pdf
                        tg.create_task(download_url(filepath, backup_url, session, log_file, error_file))
                    else:
                        tg.create_task(log_file.write(f"{filepath}: Not downloaded!\n"))
                except aiohttp.ClientConnectionError as e:
                    exception_name = f"{index}: {type(e).__name__}\n"
                    print(exception_name)
                    await error_file.writ(exception_name)
    except* Exception as es:
        for e in es.exceptions:
            exception_name = type(e).__name__
            print(exception_name)
            await error_file.write(exception_name)

async def download_columns(columns, net_config):
    async with aiohttp.ClientSession() as session, aiofiles.open(net_config["log_file"], "w") as log_file, aiofiles.open(net_config["error_file"], "w") as error_file:
        chunk_size = int(1 + len(columns) / net_config["parallel"])
        chunks = [download_chunk(columns.iloc[(i*chunk_size):min(((i+1)*chunk_size),len(columns))], session, log_file, error_file) for i in range(net_config["parallel"])]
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
        print(f"Opening excel file: {excel_config["file_name"]}")
        columns = excel_readcolumns(excel_config)
    except IOError as e:
        print(f"Failed to open file: {excel_config["file_name"]}, as it was written in {config_file}")
    asyncio.run(download_columns(columns, net_config))

    

if __name__ == "__main__":
    main()