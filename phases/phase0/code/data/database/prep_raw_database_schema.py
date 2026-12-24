"""Create the SQLite tables used by the local data store."""

import sqlite3


def connect_database(database_path):
    """Input: SQLite database path
    Output: SQLite connection with foreign keys enabled"""
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables(connection):
    """Input: SQLite connection
    Output: required tables exist"""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS space_weather (
            time_us INTEGER PRIMARY KEY,
            f107_sfu REAL NOT NULL,
            f107a_sfu REAL NOT NULL,
            f107a_last81_sfu REAL,
            ap_daily REAL NOT NULL,
            ap_now REAL NOT NULL,
            ap_3h REAL NOT NULL,
            ap_6h REAL NOT NULL,
            ap_9h REAL NOT NULL,
            ap_12_to_33h_avg REAL NOT NULL,
            ap_36_to_57h_avg REAL NOT NULL,
            f107_data_type TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS geomagnetic (
            time_us INTEGER PRIMARY KEY,
            sym_h_nt REAL,
            ae_nt REAL,
            sym_h_version INTEGER,
            ae_version INTEGER
        );

        CREATE TABLE IF NOT EXISTS swarm_a_states (
            time_us INTEGER PRIMARY KEY,
            x_m REAL NOT NULL,
            y_m REAL NOT NULL,
            z_m REAL NOT NULL,
            vx_m_s REAL NOT NULL,
            vy_m_s REAL NOT NULL,
            vz_m_s REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS swarm_a_density (
            time_us INTEGER PRIMARY KEY,
            latitude_deg REAL NOT NULL,
            longitude_deg REAL NOT NULL,
            altitude_m REAL NOT NULL,
            rho_l2_kg_m3 REAL,
            rho_l2_orbitmean_kg_m3 REAL
        );
        """
    )


def create_driver_tables(connection):
    """Input: SQLite connection
    Output: model-driver source tables exist"""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS supermag_sme (
            time_us INTEGER PRIMARY KEY,
            sme_nt REAL
        );

        CREATE TABLE IF NOT EXISTS gfz_ap (
            time_us INTEGER PRIMARY KEY,
            ap REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS solar_daily (
            time_us INTEGER PRIMARY KEY,
            f107_obs_sfu REAL NOT NULL,
            f107_obs_center81_sfu REAL NOT NULL,
            f107_data_type TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS driver_metadata (
            name TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )
