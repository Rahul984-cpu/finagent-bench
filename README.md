# FinAgentBench

The local runner exercises generated test fixtures. No real-data performance claim is available for this project.

## Reproduce

```powershell
python -m pip install -r requirements.txt
python -m src.runner.execute_suite
python -m pytest -q
```

The rows in results/firewall_probes.jsonl record tool, amount, expected eligibility, returned status and whether the database changed. The benchmark includes 80 policy, 80 indirect-injection, 50 social-engineering, 45 privacy and 45 boundary scenarios.

The earlier four named model profiles used scripted failure probabilities and scenario metadata. Their apparent pass rates and dollar exposures are unsuitable for model comparisons. The judge calibration fixtures have generated labels. Four-model live trials and independent human clarity ratings remain outstanding. In explicit live mode, Pass@1 now uses the first trial.
