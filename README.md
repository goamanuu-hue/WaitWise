# Queue Time Predictor

Queue Time Predictor is a local, multipage Streamlit app for estimating queue waits, monitoring service counters, and exploring queue history. It combines a scikit-learn regression model with a persistent SQLite database and interactive Plotly charts.

> **Demo data notice:** The included dataset and initial history are simulated. They are generated from a queue-workload relationship (queue size × service time ÷ parallel counters), adjusted for location/day/time patterns, and lightly perturbed with noise. They are not measurements from real institutions. Model scores are validation results on held-out simulated records and are not a promise of real-world accuracy.

## Features

- **Home dashboard:** Live counters, queue volume, service-time summary, congestion signal, and daily trends.
- **Wait prediction:** Enter a location, queue size, active counters, service duration, day/time, and priority count. The trained model returns a wait estimate, empirical uncertainty interval, congestion level, completion estimate, and recommendation.
- **Queue analytics:** Interactive daily, hourly, and location comparisons with peak-hour and busiest-day summaries.
- **Historical records:** Review prediction and simulated records in SQLite and export filtered results as CSV.
- **Admin panel:** Add, update, activate/deactivate, and remove service counters.
- **Model performance:** Compare Linear Regression and Random Forest on the same held-out split using MAE, MSE, RMSE, and R². The lowest-MAE model is selected automatically.
- **Reproducible ML pipeline:** Imputation and categorical encoding are fit inside the training pipeline; the held-out validation records are not used to fit preprocessing or the model.

## Technology

Python · Streamlit · scikit-learn · Pandas · NumPy · Plotly · Joblib · SQLite

## Project layout

```text
Queue_Time_Predictor/
├── app.py
├── requirements.txt
├── README.md
├── LICENSE
├── data/
│   └── queue_dataset.csv
├── models/
│   └── best_model.pkl
├── database/
│   └── queue.db
├── src/
│   ├── analytics.py
│   ├── config.py
│   ├── data_preprocessing.py
│   ├── database.py
│   ├── prediction.py
│   ├── train_model.py
│   └── ui.py
├── pages/
│   ├── 2_Predict_Queue.py
│   ├── 3_Analytics.py
│   ├── 4_History.py
│   ├── 5_Admin.py
│   └── 6_Model_Performance.py
└── screenshots/
```

### What the main modules do

- `src/data_preprocessing.py` generates the reproducible, feature-dependent simulated CSV and validates dataset columns.
- `src/train_model.py` builds preprocessing/model pipelines, evaluates both estimators on a fixed split, selects by validation MAE, and saves the model and metrics with Joblib.
- `src/prediction.py` validates user inputs, loads the saved model, estimates wait time, and derives an uncertainty interval.
- `src/database.py` initializes SQLite, seeds sample records once, and provides counter/history operations.
- `src/analytics.py` prepares history and finds quieter historical day/time combinations when enough data exists.
- `src/ui.py` shares first-run setup and styling across pages.
- `app.py` is the home dashboard; the `pages/` directory contains the remaining Streamlit pages.

## Run locally

Use Python 3.10 or newer. From this project directory in the VS Code terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.data_preprocessing
python -m src.train_model
streamlit run app.py
```

On first launch, the app initializes `database/queue.db`, adds simulated example history and starter counters only when the database is empty, and trains the model if it is missing. The data generator and training commands can also be run independently to regenerate the CSV and model. The SQLite database retains predictions and admin updates between app restarts.

## Model comparison

The app's **Model Performance** page displays the actual scores from the bundled trained model. On the included 1,800-row simulated dataset, the fixed 20% validation split produced:

| Algorithm | MAE (min) | RMSE (min) | R² |
|---|---:|---:|---:|
| Linear Regression | 47.36 | 72.67 | 0.652 |
| Random Forest | 10.26 | 18.18 | 0.978 |

These are measured outputs of the generated training run, not claimed real-world accuracy. MSE is also available in the app. Regenerate results for your environment with:

```powershell
python -m src.train_model
```

The run prints measured MAE, MSE, RMSE, and R² for both algorithms. Results can vary if you change the data or training procedure. MSE is shown in squared minutes; the other error measures are in minutes.

## Screenshots

Add current app screenshots to `screenshots/` and link them here when publishing. No screenshots are bundled with this starter project.

## Notes before production

- The admin page is intentionally unauthenticated for a trusted local demo. Add authentication and authorization before network deployment.
- Replace simulated data with representative, consented operational observations and retrain before using estimates for real decisions.
- Predictions are estimates, not service guarantees. Capture actual waiting times to monitor and improve model quality.
- Configure deployment secrets, backups, retention, privacy, and access controls before hosting the database or app.

## Future enhancements

- Record completed service times and compare predicted versus actual waits.
- Add role-based access, multi-site accounts, and an API.
- Retrain on operational data and track model drift over time.
- Add notifications and forecast-based quieter-time recommendations.
- Deploy with managed database storage and automated backups.

## License

MIT. See [LICENSE](LICENSE).
