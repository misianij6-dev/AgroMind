# Privacy and data governance (NFR-021, section 13)

* **What is stored:** account details (name, email, optional phone and county), farms, soil records, crops, analysis
  results, and uploaded leaf images (re-encoded, metadata stripped).
* **Who can see it:** the account owner. Administrators can view records for support. Other users cannot, and the
  API is tested for this.
* **Training use:** uploaded images and farm data are **not** used to train models unless the user gives separate,
  explicit consent. No consent mechanism for training exists in this release, so no user data is used for training.
* **Retention:** images and records are kept while the account exists. Archived farms keep their history. A deletion
  policy and request process must be defined before production use.
* **Secrets:** connection strings and JWT secrets live only in environment variables, never in the repository.
* **Third parties:** farm coordinates are sent to NASA POWER, Open-Meteo and ISRIC SoilGrids to fetch data for that
  location, rounded to ~100 m. No names or emails are sent.
