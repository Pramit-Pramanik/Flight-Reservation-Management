CREATE DATABASE IF NOT EXISTS flight_reservation_demo CHARACTER SET utf8mb4;
USE flight_reservation_demo;

CREATE TABLE IF NOT EXISTS airline_data (
    A_No VARCHAR(12) PRIMARY KEY,
    A_name VARCHAR(100) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS destination_data (
    D_No VARCHAR(16) PRIMARY KEY,
    A_No VARCHAR(12) NOT NULL,
    Dest_Name VARCHAR(100) NOT NULL,
    Total_Seats INT NOT NULL CHECK (Total_Seats >= 0),
    Price DECIMAL(12,2) NOT NULL CHECK (Price > 0),
    UNIQUE KEY airline_destination (A_No, Dest_Name),
    FOREIGN KEY (A_No) REFERENCES airline_data (A_No)
);
CREATE TABLE IF NOT EXISTS users (
    Username VARCHAR(40) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    Password_hash VARCHAR(300) NOT NULL
);
CREATE TABLE IF NOT EXISTS user_booking (
    PNR CHAR(10) PRIMARY KEY,
    Username VARCHAR(80) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    D_No VARCHAR(16) NOT NULL,
    Destination VARCHAR(100) NOT NULL,
    Airline VARCHAR(100) NOT NULL,
    Seats INT NOT NULL CHECK (Seats > 0),
    Total_Cost DECIMAL(14,2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY booking_owner (Username, created_at),
    FOREIGN KEY (D_No) REFERENCES destination_data (D_No)
);
