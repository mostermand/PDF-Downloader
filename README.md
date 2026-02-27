## PDF-Downloader

This project is a python program that downloads files from a specific column in an excel file.
If the download of the file fails, it will attempt to download a backup file from a specified backup column.

### The Settings

The settings of the program are specified in konfiguration.toml.
- \[excel\] - The settings relating to how to read the excel file
    - file_name - The path to the excel file that contains the columns of files to download
    - sheet_n - The sheet number where the columns are found
    - index_column - The column used to index the rows. The files are named after the entries in this column.
    - main_column_name - The name of the column containing the urls to pdf files
    - backup_column_name - The name of the backup column for when downloading from the main column fails
- \[net\] - The settings relating to network usage and how to download the files
    - parallel - How many files to attempt to download in parallel.
    - download_folder - The path to the directory where the downloaded files are saved.

### The Code

The code is in `main.py`.

The first function run is `main()`

`main()` does the following:
- Opens the configuration file konfiguration.toml and reads it as a toml file according to [The Settings](#the-settings).
- Opens the excel file with pandas and makes a dataframe, `columns`, of the columns given by `main_column_name` `backup_column_name` in konfiguration.toml.
- asyncio.runs `download_columns(columns, net_config)` with the columns and the \[net\] part of the configuration.

`download_columns(columns, net_config)` does the following:
- Starts an aiohttp session
- Splits `columns` into `parallel` chunks of equal number of rows, and concurrently inputs them into `download_chunk(chunk, session)` with `asyncio.gather`

`async def download_chunk(chunk, session, log_file)` iterates over each row in session and:
- For the main column:
    - Verifies that it is prefixed with the strings: `http://` or `https://`.
    - Do a get request, verify it has status code 200 and `Content-Type: pdf`.
    - Write pdf to file and log whether it succeded.
- If that fails do the same for the backup column.
- `for _, (index, row) in zip(range(10), chunk.iterrows())` is used to limit to 10 iterations

### Flaws / What more could be done
- Logging and error:
    - The program needs to log what it is doing, in particular which files it is downloading and which not, so the user can review it and verify that it does the correct thing. This could be a challenge in an asynchronous setting.
        - aiofiles has been used as an attempted solution; pdfs need to be switched to async file io.
    - The program should catch more errors and give useful error messages.
- The program should correctly handle `file://` 'adresses'.
- The error messages and configuration options are in English; consider changing to Danish.
- The program disables SSL verification. This is a security problem.
- Do unit tests.
- `download_chunks` has too much interleaved io, perhaps it should be cleaned up.
- Downloaded pdfs are written to file using synchronous IO. Perhaps switch to using asynchronous io with aiofiles.
- The program treats empty cells as invalid protocol; should be specially dealt with
