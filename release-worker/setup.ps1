$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-Wrangler {
    & npx.cmd --yes wrangler@4 @args
    if ($LASTEXITCODE -ne 0) { throw 'Wrangler failed. See the output above.' }
}
function Telegram($Method, $Body = @{}) {
    try {
        $r = Invoke-RestMethod -Uri ("https://api.telegram.org/bot" + $script:token + "/" + $Method) -Method Post -ContentType 'application/json' -Body ($Body | ConvertTo-Json -Depth 8 -Compress)
        if (-not $r.ok) { throw 'API returned an error' }
        return $r.result
    } catch { throw ("Telegram request failed: " + $Method + ". Check bot configuration and connection.") }
}
function Read-Id($Prompt, $Pattern) {
    do { $v = (Read-Host $Prompt).Trim() } until ($v -match $Pattern)
    return $v
}
try {
    if (-not (Get-Command npx.cmd -ErrorAction SilentlyContinue)) { throw 'Install Node.js LTS first: https://nodejs.org/' }
    $local = Join-Path $env:LOCALAPPDATA 'CapCutAutoEditor\telegram.json'
    $saved = $null
    if (Test-Path $local) { $saved = Get-Content -Raw -Encoding UTF8 $local | ConvertFrom-Json }
    $script:token = [string]$saved.token
    if (-not $script:token) {
        $sec = Read-Host 'Telegram bot token (hidden)' -AsSecureString
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
        try { $script:token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    }
    $me = Telegram 'getMe'
    Write-Host ('Found bot: @' + $me.username)
    $info = Telegram 'getWebhookInfo'
    if ($info.url) { throw 'This bot already has an active webhook. Stop: replacing it could break another service. Inspect the existing webhook first.' }
    $ids = @(([string]$saved.chats) -split '[,\s;]+' | Where-Object { $_ -match '^-\d+$' } | Select-Object -Unique)
    if ($ids.Count -eq 1) {
        $chat = $ids[0]
        Write-Host ('Saved group Chat ID: ' + $chat)
        if ((Read-Host 'Use this group? [Y/n]') -eq 'n') { $chat = Read-Id 'Group Chat ID' '^-\d+$' }
    } else { $chat = Read-Id 'Group Chat ID (from TikTok Zavod settings)' '^-\d+$' }
    Write-Host 'Make sure group privacy is disabled in BotFather. The bot must be in the group.'
    Write-Host 'We will read pending Telegram updates to identify two users. Older tracks must be registered with /add later.'
    if ((Read-Host 'Proceed? [y/N]') -ne 'y') { throw 'Setup cancelled.' }
    $suffix = Get-Random -Minimum 100000 -Maximum 999999
    $ownerCommand = "/setupowner$suffix@$($me.username)"
    $brotherCommand = "/setupbrother$suffix@$($me.username)"
    Write-Host "Send this command YOURSELF in the group: $ownerCommand"
    Write-Host "Ask your BROTHER to send: $brotherCommand"
    $ownerId = $null; $brotherId = $null; $offset = 0
    while (-not $ownerId -or -not $brotherId) {
        $updates = @(Telegram 'getUpdates' @{offset=$offset;timeout=15;limit=100;allowed_updates=@('message','edited_message','callback_query')})
        foreach ($u in $updates) {
            if ($null -eq $u) { continue }
            $offset = [Math]::Max($offset, [long]$u.update_id + 1)
            $m = $u.message
            if (-not $m -or $m.from.is_bot -or [string]$m.chat.id -ne $chat) { continue }
            if ($m.text -eq $ownerCommand) { $ownerId = [string]$m.from.id }
            if ($m.text -eq $brotherCommand) { $brotherId = [string]$m.from.id }
        }
        if ($ownerId -and $brotherId -and $ownerId -eq $brotherId) { throw 'Owner and brother must send their commands from different accounts. Restart setup.' }
    }
    Write-Host 'Both accounts identified.'
    Write-Host 'Log in to Cloudflare and keep the Workers Free plan. No paid plan is needed.'
    Invoke-Wrangler login
    $dbName = 'tiktok-zavod-releases'
    $dbs = @(Invoke-Wrangler d1 list --json | Out-String | ConvertFrom-Json)
    if (-not ($dbs | Where-Object { $_.name -eq $dbName })) {
        Invoke-Wrangler d1 create $dbName --update-config=false
        $dbs = @(Invoke-Wrangler d1 list --json | Out-String | ConvertFrom-Json)
    }
    $db = $dbs | Where-Object { $_.name -eq $dbName } | Select-Object -First 1
    if (-not $db.uuid) { throw 'Could not identify D1 database.' }
    $config = Get-Content -Raw -Encoding UTF8 'wrangler.toml'
    $config = $config.Replace('REPLACE_WITH_D1_DATABASE_ID', [string]$db.uuid)
    $config += @"

[vars]
CHAT_ID = "$chat"
OWNER_ID = "$ownerId"
BROTHER_ID = "$brotherId"
"@
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'wrangler.local.toml'), $config, (New-Object Text.UTF8Encoding($false)))
    Invoke-Wrangler d1 execute $dbName --remote --file=schema.sql --config wrangler.local.toml --yes
    Invoke-Wrangler deploy --config wrangler.local.toml
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret = -join ($bytes | ForEach-Object { $_.ToString('x2') })
    $script:token | & npx.cmd --yes wrangler@4 secret put BOT_TOKEN --config wrangler.local.toml
    if ($LASTEXITCODE -ne 0) { throw 'Could not save bot secret.' }
    $secret | & npx.cmd --yes wrangler@4 secret put WEBHOOK_SECRET --config wrangler.local.toml
    if ($LASTEXITCODE -ne 0) { throw 'Could not save webhook secret.' }
    do { $url = (Read-Host 'Paste the https://...workers.dev URL printed by deploy').Trim().TrimEnd('/') } until ($url -match '^https://[a-z0-9.-]+\.workers\.dev$')
    $health = Invoke-WebRequest -UseBasicParsing -Uri ($url + '/health')
    if ($health.StatusCode -ne 200 -or $health.Content -ne 'OK') { throw 'Worker health check failed.' }
    if ((Telegram 'getWebhookInfo').url) { throw 'A webhook appeared during setup. Stopping rather than replacing it.' }
    $null = Telegram 'setWebhook' @{url=($url+'/telegram');secret_token=$secret;allowed_updates=@('message','edited_message','callback_query');max_connections=1}
    $installed = Telegram 'getWebhookInfo'
    if ($installed.url -ne ($url+'/telegram')) { throw 'Webhook verification failed.' }
    Write-Host 'Installed. Ask your brother to send a new MP3 with a date, then run /releases in the group.' -ForegroundColor Green
} finally {
    $script:token = $null
    $secret = $null
}
