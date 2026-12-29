CREATE TABLE annual (
  region TEXT NOT NULL CHECK(region IN ('Andhra Pradesh','India')),
  year TEXT NOT NULL,
  schools INTEGER NOT NULL CHECK(schools>0),
  girls INTEGER NOT NULL CHECK(girls>=0),
  boys INTEGER NOT NULL CHECK(boys>=0),
  enrollment INTEGER NOT NULL CHECK(enrollment=girls+boys AND enrollment>0),
  school_page INTEGER NOT NULL CHECK(school_page BETWEEN 1 AND 2),
  enrollment_page INTEGER NOT NULL CHECK(enrollment_page BETWEEN 3 AND 7),
  PRIMARY KEY(region,year)
) STRICT;

CREATE TABLE district (
  district TEXT PRIMARY KEY,
  "2023-24" INTEGER NOT NULL CHECK("2023-24">0),
  "2024-25" INTEGER NOT NULL CHECK("2024-25">0)
) STRICT;

CREATE VIEW history AS
SELECT *, 1.0*enrollment/schools AS learners_per_school,
  1.0*enrollment / LAG(enrollment) OVER series - 1 AS growth,
  1.0*schools / LAG(schools) OVER series - 1 AS school_growth,
  100.0*enrollment / FIRST_VALUE(enrollment) OVER series AS enrollment_index,
  100.0*schools / FIRST_VALUE(schools) OVER series AS school_index
FROM annual WINDOW series AS (PARTITION BY region ORDER BY year);

CREATE VIEW district_changes AS
SELECT *, "2024-25"-"2023-24" AS change,
       1.0*"2024-25"/"2023-24"-1 AS growth
FROM district;
