import pandas as pd

from eda_case_study.analysis import cohort_retention, monthly_acquisition, next_month_retention


def example_lines():
    return pd.DataFrame(
        {
            "CustomerID": [1, 1, 2, 2, 3],
            "Month": [1, 2, 1, 3, 3],
            "FirstMonth": [1, 1, 1, 1, 3],
        }
    )


def test_monthly_acquisition_includes_empty_months():
    result = monthly_acquisition(example_lines())
    assert len(result) == 12
    assert result.loc[1] == 2
    assert result.loc[3] == 1
    assert result.loc[2] == 0


def test_next_month_retention_uses_active_customer_sets():
    result = next_month_retention(example_lines())
    assert result.loc[1] == 0.5
    assert result.loc[2] == 0.0
    assert pd.isna(result.loc[12])


def test_cohort_matrix_is_percent_and_truncates_unobserved_future():
    result = cohort_retention(example_lines())
    assert result.loc[1, 0] == 100
    assert result.loc[1, 1] == 50
    assert result.loc[1, 2] == 50
    assert pd.isna(result.loc[3, 1])
