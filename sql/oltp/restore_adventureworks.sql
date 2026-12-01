IF DB_ID(N'AdventureWorks2016') IS NULL
BEGIN
    RESTORE DATABASE AdventureWorks2016
    FROM DISK = N'/var/opt/mssql/backup/AdventureWorks2016.bak'
    WITH
        MOVE N'AdventureWorks2016_Data' TO N'/var/opt/mssql/data/AdventureWorks2016_Data.mdf',
        MOVE N'AdventureWorks2016_Log' TO N'/var/opt/mssql/data/AdventureWorks2016_Log.ldf',
        RECOVERY;
END
GO
