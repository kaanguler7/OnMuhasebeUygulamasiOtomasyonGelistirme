from sqlalchemy import BigInteger, Integer, Text
from sqlalchemy.dialects import mysql


ID_TYPE = (
    BigInteger()
    .with_variant(Integer(), "sqlite")
    .with_variant(mysql.BIGINT(unsigned=True), "mysql")
)

LONG_TEXT_TYPE = Text().with_variant(mysql.LONGTEXT(), "mysql")

