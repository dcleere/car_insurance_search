# car_insurance_search

The Mistral Agents SDK project is in [`car-insurance-ireland`](car-insurance-ireland/README.md). It compares sourced public car-insurance estimates in Ireland and does not submit applications or purchase cover.

## CI

[GitHub Actions](.github/workflows/ci.yml) runs the Python 3.12 test suite on pushes to `main`, pull requests targeting `main`, and manual workflow dispatches. The tests use synthetic data and require no API keys or live web access.
