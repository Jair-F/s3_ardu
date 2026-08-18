import datetime
import argparse

from pymavlink import mavutil
from pymavlink.dialects.v20.ardupilotmega import MAVLink_gps_raw_int_message
from astropy.time import Time


def is_valid_gps_point(hdop:float, sats:int) -> bool:
    return hdop < 2.0 and sats > 4

def mav_gps_raw_msg_to_datetime(mav_msg: MAVLink_gps_raw_int_message) -> datetime.datetime:
    gms = mav_msg.GMS / 1000.0
    gwk = mav_msg.GWk
    total_gps_seconds = (gwk * 604800) + gms
    return Time(total_gps_seconds, format="gps", scale="tai").datetime

def find_end_point(log_file: str) -> datetime.datetime | None:
    mlog = mavutil.mavlink_connection(log_file)
    
    # Gather all file positions from the internal matrices
    all_offsets = []
    for type_list in mlog.offsets:
        if type_list:
            all_offsets.extend(type_list)
            
    all_offsets.sort()
    
    print(f"Total parsed chronological messages: {len(all_offsets)}")
    print("Scanning log messages from back to front...")
    
    for offset in reversed(all_offsets):
        mlog.filehandle.seek(offset)
        
        # FIX: Synchronize pymavlink's state variables so it doesn't think it's at EOF
        mlog.offset = offset
        mlog.remaining = mlog.data_len - offset
        
        msg = mlog.recv_msg()
        if msg is not None and msg.get_type() in ["GPS", "GPS_RAW_INT"]:
            if is_valid_gps_point(msg.HDop, msg.NSats):
                # print(f"Found final GPS point at byte offset: {offset}")
                return mav_gps_raw_msg_to_datetime(msg)
                
    return None

def find_start_point(log_file:str) -> datetime.datetime|None:
    mlog = mavutil.mavlink_connection(log_file)
    while True:
        msg = mlog.recv_match(type=["GPS", "GPS_RAW_INT"])
        if msg is None:
            break  # End of file

        # isinstance(msg, MAVLink_gps_raw_int_message)
        if is_valid_gps_point(msg.HDop, msg.NSats):
            # print(f"Type: {msg.get_type()} | Data: {msg}")
            return mav_gps_raw_msg_to_datetime(msg)

    # print("--- REACHED THE END OF THE LOG ---")
    return None


def get_name_from_log(log_file:str)->str:
    first_gps_time = find_start_point(log_file)
    last_gps_time = find_end_point(log_file)

    fmt = "%Y_%m_%d_%H-%M-%S"
    log_name = F"{first_gps_time.strftime(fmt)}---{last_gps_time.strftime(fmt)}"
    return log_name

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Get Directory Name for uploading logs from bin log start and end time."
    )
    parser.add_argument(
        "--log",
        default="upload/00000001.BIN",
        help="Path to the .BIN log file",
    )

    args = parser.parse_args()

    print(get_name_from_log(args.log))
