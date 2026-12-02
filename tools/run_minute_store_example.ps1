param(
    [Parameter(Mandatory)] [ValidateSet('KR', 'US')] [string] $Market,
    [Parameter(Mandatory)] [string] $SessionDate,
    [Parameter(Mandatory)] [string] $ArchiveDir,
    [Parameter(Mandatory)] [string] $OutputRoot
)

python -m tradingagents.dataflows.minute_store collect --market $Market --date $SessionDate `
    --from-archive $ArchiveDir --lookback-days 5 --root $OutputRoot
exit $LASTEXITCODE
