# Ensure script runs with administrative privileges
if (-not ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Error "You must run this script as an Administrator."
    exit
}

# Install PSWindowsUpdate module if not already installed
if (-not (Get-Module -ListAvailable -Name PSWindowsUpdate)) {
    Write-Host "Installing PSWindowsUpdate module..."
    Install-PackageProvider -Name NuGet -Force
    Install-Module -Name PSWindowsUpdate -Force
}

# Import the module
Import-Module PSWindowsUpdate

# Check for available updates
Write-Host "Checking for available updates..."
$updates = Get-WindowsUpdate -AcceptAll -IgnoreReboot

if ($updates.Count -eq 0) {
    Write-Host "No updates available."
} else {
    Write-Host "$($updates.Count) updates found:"
    $updates | ForEach-Object { Write-Host " - $($_.Title)" }

    try {
        # Install updates
        Write-Host "Installing updates..."
        $installResults = Install-WindowsUpdate -AcceptAll -IgnoreReboot -AutoReboot -Verbose

        # Display installed updates
        Write-Host "Installed updates:"
        $installResults | ForEach-Object {
            if ($_.Result -eq "Succeeded") {
                Write-Host " - $($_.Title)"
            }
        }
    } catch {
        Write-Error "An error occurred during update installation: $_"
    }
}

#Write-Host "Update process completed." 
