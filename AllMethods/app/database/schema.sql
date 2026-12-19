-- Database and table for the Employee API.
-- Safe to run more than once. Apply it with:
--   mysql -u root -p < AllMethods/app/database/schema.sql

CREATE DATABASE IF NOT EXISTS employees;
USE employees;

CREATE TABLE IF NOT EXISTS employees (
    emp_no     INT         NOT NULL,
    birth_date DATE        NOT NULL,
    first_name VARCHAR(14) NOT NULL,
    last_name  VARCHAR(16) NOT NULL,
    gender     ENUM('M', 'F') NOT NULL,
    hire_date  DATE        NOT NULL,
    PRIMARY KEY (emp_no)
);
