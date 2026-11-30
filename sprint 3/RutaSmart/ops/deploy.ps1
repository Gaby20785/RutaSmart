param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("staging", "production")]
    [string]$Environment
)

$ErrorActionPreference = "Stop"
$envFile = ".env.$Environment"
if (-not (Test-Path -LiteralPath $envFile)) {
    throw "Copia .$envFile.example a $envFile y configura secretos únicos antes de desplegar."
}

docker compose --project-name "rutasmart-$Environment" --env-file $envFile up --build -d
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose no pudo desplegar el entorno $Environment."
}
docker compose --project-name "rutasmart-$Environment" --env-file $envFile ps
