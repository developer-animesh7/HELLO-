# Clean caches and remove duplicate files in the repo (Windows PowerShell)
# - Clears common frontend and Python caches
# - Finds duplicate files by content hash and deletes duplicates, keeping the first copy
# - Writes a detailed log to cleanup_logs\cleanup-<timestamp>.log

param(
		[switch]$WhatIf,               # Dry-run; show actions without deleting
		[switch]$NoDuplicates,         # Skip duplicate detection/removal
		[switch]$VerboseLog            # Include per-file logs
)

$ErrorActionPreference = 'Stop'

function New-LogFile {
		$logDir = Join-Path -Path (Get-Location) -ChildPath 'cleanup_logs'
		if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
		$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
		$log = Join-Path $logDir "cleanup-$stamp.log"
		New-Item -ItemType File -Path $log -Force | Out-Null
		return $log
}

function Write-Log {
		param([string]$Message, [string]$Level = 'INFO')
		$line = "[$(Get-Date -Format 'u')] [$Level] $Message"
		$line | Out-File -FilePath $Global:LogFile -Append -Encoding utf8
		Write-Host $line
}

$Global:LogFile = New-LogFile
Write-Log "Starting cleanup in '$(Get-Location)'" 'START'

# Paths to exclude from traversal (heavy/managed folders)
$excludeDirs = @(
		'.git', 'node_modules', 'venv', '.venv', '.mypy_cache', '.ruff_cache',
		'.pytest_cache', '.idea', '.vscode', '.husky', 'dist', 'build', 'out',
		'coverage', '.turbo', '.gradle', '.parcel-cache'
)

# Cache targets to remove
$targets = @(
		# Frontend/Next.js
		'frontend-nextjs/.next',
		'frontend-nextjs/.eslintcache',
		'frontend-nextjs/node_modules/.cache',
		# Python
		'**/__pycache__',
		'.pytest_cache',
		'.mypy_cache',
		'.ruff_cache',
		'**/.ipynb_checkpoints',
		# General
		'.cache'
)

function Remove-Path {
		param([string]$PathToRemove)
		if (Test-Path $PathToRemove) {
				if ($WhatIf) {
						Write-Log "[DRY-RUN] Would remove: $PathToRemove" 'DRY'
				} else {
						Write-Log "Removing: $PathToRemove" 'DELETE'
						Remove-Item -Recurse -Force -LiteralPath $PathToRemove -ErrorAction SilentlyContinue
				}
		}
}

# Expand glob patterns like **/__pycache__ safely
function Expand-Target {
		param([string]$Pattern)
		if ($Pattern -like '**/*' -or $Pattern -like '**/*') {
				$parts = $Pattern -split '\*\*\\'
				$root = Get-Location
				Get-ChildItem -Path $root -Recurse -Directory -Force -ErrorAction SilentlyContinue |
						Where-Object { $excludeDirs -notcontains $_.Name } |
						Where-Object { $_.FullName -like "*$($parts[-1])" }
		} else {
				if (Test-Path $Pattern) { Get-Item $Pattern } else { $null }
		}
}

# 1) Remove caches
Write-Log 'Removing cache folders...'
foreach ($t in $targets) {
		if ($t -like '**/*') {
				# handle glob (**/name)
				Get-ChildItem -Path . -Recurse -Force -Directory -ErrorAction SilentlyContinue |
					Where-Object { $excludeDirs -notcontains $_.Name } |
					Where-Object { $_.FullName -like "*$($t.TrimStart('*','/','\'))" } |
					ForEach-Object { Remove-Path $_.FullName }
		} else {
				Remove-Path $t
		}
}

# Remove stray *.pyc files
Write-Log 'Removing *.pyc files...'
Get-ChildItem -Path . -Recurse -File -Filter *.pyc -ErrorAction SilentlyContinue |
	Where-Object { $excludeDirs -notcontains $_.Directory.Name } |
	ForEach-Object {
		if ($WhatIf) { Write-Log "[DRY-RUN] Would delete: $($_.FullName)" 'DRY' }
		else {
			if ($VerboseLog) { Write-Log "Deleting: $($_.FullName)" 'DELETE' }
			Remove-Item -Force -LiteralPath $_.FullName -ErrorAction SilentlyContinue
		}
	}

if (-not $NoDuplicates) {
	# 2) Find and remove duplicate files by SHA256 hash
	Write-Log 'Scanning for duplicate files (by hash), excluding common vendor directories...'
	$hashMap = @{}
	$duplicates = @()

	Get-ChildItem -Path . -Recurse -File -ErrorAction SilentlyContinue |
		Where-Object {
			$p = $_.FullName
			# Exclude heavy/vendor/cache directories
			($excludeDirs | ForEach-Object { $p -notlike "*\$_*" }) -notcontains $false
		} |
		ForEach-Object {
			try {
				$h = Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName
				if ($hashMap.ContainsKey($h.Hash)) {
					$duplicates += [PSCustomObject]@{ Hash=$h.Hash; Keep=$hashMap[$h.Hash]; Remove=$_.FullName }
				} else {
					$hashMap[$h.Hash] = $_.FullName
				}
			} catch { if ($VerboseLog) { Write-Log "Hash failed: $($_.FullName) :: $($_.Exception.Message)" 'WARN' } }
		}

	if ($duplicates.Count -gt 0) {
		Write-Log ("Found {0} duplicate files (will keep the first encountered copy)" -f $duplicates.Count)
		foreach ($d in $duplicates) {
			if ($WhatIf) {
				Write-Log "[DRY-RUN] Would delete duplicate: $($d.Remove) (keeping $($d.Keep))" 'DRY'
			} else {
				try {
					if ($VerboseLog) { Write-Log "Deleting duplicate: $($d.Remove) (keeping $($d.Keep))" 'DELETE' }
					Remove-Item -Force -LiteralPath $d.Remove -ErrorAction SilentlyContinue
				} catch { Write-Log "Failed to delete duplicate: $($d.Remove) :: $($_.Exception.Message)" 'ERROR' }
			}
		}
	} else {
		Write-Log 'No duplicate files found.'
	}
}

Write-Log 'Cleanup complete.' 'DONE'
Write-Host "\nLog file:" -ForegroundColor Cyan
Write-Host $Global:LogFile -ForegroundColor Yellow
