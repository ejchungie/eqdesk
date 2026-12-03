from enum import Enum

class Regions(Enum):
    # full name, code, short (two letters, used in universe names such as <short>_VOLUME_<size>)
    SOUTH_KOREA=("SOUTH KOREA","KR","KR")
    UNITED_STATES=("UNITED STATES","USA","US")
    JAPAN=("JAPAN","JP","JP")
    CHINA=("CHINA","CN","CN")
    UNITED_KINGDOM=("UNITED Kingdom","UK","UK")

    def __init__(self,full_name,code,short):
        self.full_name = full_name
        self.code = code
        self.short = short
