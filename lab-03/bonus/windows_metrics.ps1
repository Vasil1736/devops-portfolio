
param(
    [string]$Metric = "ALL"
)

$ErrorActionPreference = "Stop"

try {
    if ($Metric -eq "ALL" -or $Metric -eq "CPU") {
        $cpu = (Get-CimInstance Win32_Processor |
            Measure-Object -Property LoadPercentage -Average).Average

        if ($null -eq $cpu) {
            throw "CPU value unavailable"
        }

        Write-Output "CPU=$([math]::Round($cpu, 2))"
    }

    if ($Metric -eq "ALL" -or $Metric -eq "RAM") {
        $os = Get-CimInstance Win32_OperatingSystem

        $ram = (1 - $os.FreePhysicalMemory /
            $os.TotalVisibleMemorySize) * 100

        Write-Output "RAM=$([math]::Round($ram, 2))"
    }

    if ($Metric -eq "ALL" -or $Metric -eq "DISK") {
        $drive = "D:"

        $diskInfo = Get-CimInstance Win32_LogicalDisk `
            -Filter "DeviceID='$drive'"

        if ($null -eq $diskInfo -or $diskInfo.Size -eq 0) {
            throw "Disk unavailable"
        }

        $disk = (1 - $diskInfo.FreeSpace /
            $diskInfo.Size) * 100

        Write-Output "DISK=$([math]::Round($disk, 2))"
    }
}
catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
