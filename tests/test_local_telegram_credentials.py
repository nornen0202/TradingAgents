"""Real DPAPI roundtrip without production credentials or network."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest

PS = shutil.which("powershell.exe")
pytestmark = pytest.mark.skipif(os.name != "nt" or not PS, reason="Windows DPAPI")
HELPER = Path(__file__).resolve().parents[1] / "tools/local_telegram_credentials.ps1"


def test_dpapi_import_is_scoped_and_fails_closed_for_other_bot(tmp_path):
    script = r'''
$ErrorActionPreference = 'Stop'
. $env:TA_TEST_HELPER
$env:TELEGRAM_BOT_TOKEN = 'other-project:fixture'
$env:TELEGRAM_NOTIFICATION_CHAT_ID = '222'
$p = Join-Path $env:TA_TEST_DIR 'fixture.xml'
function SecureFixture([string] $text) {
    $result = [Security.SecureString]::new()
    foreach ($ch in $text.ToCharArray()) { $result.AppendChar($ch) }
    return $result
}
[pscustomobject]@{ Project='TradingAgents'; BotId='8432004971';
    BotToken=(SecureFixture '8432004971:offline_fixture');
    ChatId=(SecureFixture '111') } | Export-Clixml -LiteralPath $p
if ((Get-Content -LiteralPath $p -Raw).Contains('offline_fixture')) { throw 'plaintext persisted' }
if (-not (Import-TradingAgentsTelegramCredentials -Path $p)) { throw 'load failed' }
if ($env:TRADINGAGENTS_TELEGRAM_BOT_TOKEN -cne '8432004971:offline_fixture') { throw 'wrong token' }
if ($env:TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID -cne '111') { throw 'wrong recipient' }
if ($env:TELEGRAM_BOT_TOKEN) { throw 'generic leaked to child' }
$bad = Import-Clixml -LiteralPath $p
$bad.BotId = '8877491087'
$bad | Export-Clixml -LiteralPath $p
if (Import-TradingAgentsTelegramCredentials -Path $p) { throw 'wrong identity accepted' }
if ($env:TRADINGAGENTS_TELEGRAM_BOT_TOKEN) { throw 'failed import retained credential' }
if ($env:TELEGRAM_NOTIFICATION_CHAT_ID) { throw 'generic recipient leaked to child' }
Write-Output 'PASS'
'''
    env = {**os.environ, "TA_TEST_HELPER": str(HELPER), "TA_TEST_DIR": str(tmp_path)}
    # PowerShell 7's inherited module path must not shadow Windows 5.1 modules.
    env.pop("PSModulePath", None)
    result = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", script],
                            env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "PASS" in result.stdout
