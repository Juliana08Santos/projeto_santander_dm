# UTF-8 BOM
# Adicionar Airflow ao docker-compose.yml

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  ADICIONAR AIRFLOW AO PROJETO" -ForegroundColor Yellow
Write-Host "========================================`n" -ForegroundColor Cyan

$dockerCompose = @"
  # ============================================
  # AIRFLOW - Batch ETL Orchestration
  # ============================================
  
  postgres-airflow:
    image: postgres:15
    container_name: postgres-airflow
    environment:
      POSTGRES_USER: airflow
      POSTGRES_PASSWORD: airflow
      POSTGRES_DB: airflow
    ports:
      - "5433:5432"
    volumes:
      - postgres-airflow-data:/var/lib/postgresql/data
    networks:
      - santander_network

  airflow-webserver:
    image: apache/airflow:2.8.0-python3.11
    container_name: airflow-webserver
    depends_on:
      - postgres-airflow
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres-airflow/airflow
      AIRFLOW__CORE__FERNET_KEY: 'UKMzEm3yIuFYEq1y3-2FxPNWSVwRASpahmQ9kQfEr8E='
      AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'true'
      AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
      AIRFLOW__API__AUTH_BACKENDS: 'airflow.api.auth.backend.basic_auth'
      AIRFLOW__WEBSERVER__EXPOSE_CONFIG: 'true'
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./airflow/logs:/opt/airflow/logs
      - ./airflow/plugins:/opt/airflow/plugins
      - ./data:/opt/airflow/data
      - ./src:/opt/airflow/src
    ports:
      - "8080:8080"
    command: >
      bash -c "
      airflow db init &&
      airflow users create --username admin --password admin --firstname Admin --lastname User --role Admin --email admin@example.com || true &&
      airflow webserver
      "
    networks:
      - santander_network

  airflow-scheduler:
    image: apache/airflow:2.8.0-python3.11
    container_name: airflow-scheduler
    depends_on:
      - postgres-airflow
      - airflow-webserver
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres-airflow/airflow
      AIRFLOW__CORE__FERNET_KEY: 'UKMzEm3yIuFYEq1y3-2FxPNWSVwRASpahmQ9kQfEr8E='
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./airflow/logs:/opt/airflow/logs
      - ./airflow/plugins:/opt/airflow/plugins
      - ./data:/opt/airflow/data
      - ./src:/opt/airflow/src
    command: airflow scheduler
    networks:
      - santander_network

volumes:
  postgres-airflow-data:
"@

Write-Host "[1/3] Backup do docker-compose.yml..." -ForegroundColor Yellow
Copy-Item "docker-compose.yml" "docker-compose.yml.backup"
Write-Host "  [OK] Backup criado`n" -ForegroundColor Green

Write-Host "[2/3] Adicionando Airflow ao docker-compose.yml..." -ForegroundColor Yellow
# Adicionar antes do final do arquivo (antes de volumes: ou networks:)
$content = Get-Content "docker-compose.yml" -Raw
$insertPoint = $content.IndexOf("volumes:")
if ($insertPoint -eq -1) {
    $insertPoint = $content.IndexOf("networks:")
}

if ($insertPoint -gt 0) {
    $newContent = $content.Insert($insertPoint, $dockerCompose + "`n")
    Set-Content "docker-compose.yml" $newContent
    Write-Host "  [OK] Airflow adicionado`n" -ForegroundColor Green
} else {
    Write-Host "  [AVISO] Nao foi possivel inserir automaticamente" -ForegroundColor Yellow
    Write-Host "  Adicione manualmente o conteudo de airflow_services.txt`n" -ForegroundColor Yellow
    Set-Content "airflow_services.txt" $dockerCompose
}

Write-Host "[3/3] Criando estrutura de pastas..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "airflow/dags" | Out-Null
New-Item -ItemType Directory -Force -Path "airflow/logs" | Out-Null
New-Item -ItemType Directory -Force -Path "airflow/plugins" | Out-Null
Write-Host "  [OK] Pastas criadas: airflow/dags, airflow/logs, airflow/plugins`n" -ForegroundColor Green

Write-Host "========================================" -ForegroundColor Green
Write-Host "  AIRFLOW PRONTO!" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green

Write-Host "Próximos passos:" -ForegroundColor Yellow
Write-Host "  1. docker-compose up -d" -ForegroundColor White
Write-Host "  2. Aguarde ~2min (init do Airflow)" -ForegroundColor White
Write-Host "  3. Acesse: http://localhost:8080" -ForegroundColor Cyan
Write-Host "  4. User: admin / Pass: admin`n" -ForegroundColor Gray

Write-Host "========================================`n" -ForegroundColor Cyan
