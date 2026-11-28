# PARADOX installer (Windows). No admin rights needed; installs for the current user only.
# Usage: .\installers\install.ps1 [-SkillDir "$HOME\.claude\skills\paradox"]
param([string]$SkillDir = "$HOME\.claude\skills\paradox")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
python -m pip install --user -e $root
if (-not $?) { throw "pip install failed" }
New-Item -ItemType Directory -Force -Path "$SkillDir\references" | Out-Null
Copy-Item "$root\SKILL.md" "$SkillDir\SKILL.md" -Force
Copy-Item "$root\references\capabilities.md" "$SkillDir\references\capabilities.md" -Force
Write-Host "Installed CLI 'paradox' and skill at $SkillDir"
Write-Host "Uninstall: python -m pip uninstall paradox-skill; Remove-Item -Recurse '$SkillDir'"
