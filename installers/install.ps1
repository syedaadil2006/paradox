# PARADOX skill installer (Windows). Per-user, no admin rights.
#   .\installers\install.ps1                          # Claude Code + Codex (Cursor reads both)
#   .\installers\install.ps1 -Agents claude,cursor,codex,agents
#   .\installers\install.ps1 -Cli                     # also pip-install the `paradox` command
#   .\installers\install.ps1 -Uninstall
param([string[]]$Agents = @("claude", "codex"), [switch]$Cli, [switch]$Uninstall)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dirs = @{ claude = ".claude"; codex = ".codex"; cursor = ".cursor"; agents = ".agents" }
$items = @("SKILL.md", "LICENSE", "references", "scripts", "paradox")

foreach ($a in ($Agents -split ",")) {
    $a = $a.Trim().ToLower()
    if (-not $dirs.ContainsKey($a)) { throw "Unknown agent '$a'. Use: $($dirs.Keys -join ', ')" }
    $dest = Join-Path $HOME "$($dirs[$a])\skills\paradox"
    if (Test-Path $dest) {
        # Only ever replace a previous PARADOX install, never an unrelated folder.
        $skill = Join-Path $dest "SKILL.md"
        if (-not ((Test-Path $skill) -and (Select-String -Path $skill -Pattern "^name: paradox$" -Quiet))) {
            throw "$dest exists and is not a PARADOX skill; not touching it."
        }
        Remove-Item -Recurse -Force $dest
    }
    if ($Uninstall) { Write-Host "Removed $dest"; continue }
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    foreach ($i in $items) { Copy-Item -Recurse (Join-Path $root $i) $dest }
    Get-ChildItem -Path $dest -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
    Write-Host "Installed skill for $a -> $dest"
}
if ($Cli -and -not $Uninstall) {
    python -m pip install --user $root
    if (-not $?) { throw "pip install failed" }
}
if ($Uninstall) { Write-Host "If you installed the CLI: python -m pip uninstall paradox-skill" }
