import pymysql

# Expose PyMySQL as MySQLdb so Django's MySQL backend works cleanly on Windows/Linux.
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
