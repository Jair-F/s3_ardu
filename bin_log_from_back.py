from pymavlink import mavutil

log_file = "upload/log.BIN"

# Initialize connection (DFReader_binary populates mlog.offsets as a list of 256 lists)
mlog = mavutil.mavlink_connection(log_file)

# 1. Gather every single integer offset out of the 256 sub-lists
all_offsets = []
for sub_list in mlog.offsets:
    if sub_list:  # Ensure the sub-list isn't empty
        all_offsets.extend(sub_list)

# 2. Sort the raw file offsets chronologically 
all_offsets.sort()
total_messages = len(all_offsets)
print(f"Total parsed chronological messages: {total_messages}\n")
print("--- STARTING REVERSE LOG PRINT (END TO START) ---")

# 3. Loop backward through every single message in the flight history
for idx in range(total_messages - 1, -1, -1):
    offset = all_offsets[idx]
    
    # Force the file pointer to the target message position
    mlog.filehandle.seek(offset)
    
    # Read the message bytes and parse them completely
    msg = mlog.recv_msg()
    
    if msg is not None and msg.get_type() in ["GPS", "GPS_RAW_INT"]:
        # Prints every message from the literal end of the file down to the very first packet
        print(f"Index: {idx} | Offset: {offset} | Type: {msg.get_type()} | Data: {msg}")

print("--- REACHED THE START OF THE LOG ---")
