$ErrorActionPreference = "Stop"

$jobs = @(
    "a3-nomic-batch-a",
    "a3-nomic-batch-a-repeat",
    "a3-nomic-batch-b-expanded"
)

foreach ($job in $jobs) {
    $file = "k8s/$($job -replace '^a3-', '')-job.json"

    Write-Host "`nSTARTING $job" -ForegroundColor Cyan

    kubectl apply -f $file

    if ($LASTEXITCODE -ne 0) {
        throw "Could not create $job"
    }

    kubectl -n rahbar wait --for=condition=complete "job/$job" --timeout=2400s

    if ($LASTEXITCODE -ne 0) {
        kubectl -n rahbar logs "job/$job"
        throw "$job did not complete successfully"
    }

    kubectl -n rahbar logs "job/$job" |
        Tee-Object -FilePath "eval/results/$job.jsonl"

    Write-Host "COMPLETED $job" -ForegroundColor Green
}

kubectl -n rahbar get jobs

Write-Host "`nALL INGESTION JOBS COMPLETED" -ForegroundColor Green
