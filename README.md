IN PROGRESS
Not ready for use. 

Purpose:

This tool (when complete) will identify landowners and parcels that meet specific criteria for easement eligibility.

Criteria:

1. A parcel must have a river that runs through it that connects two PROTECTED wetlands.
2. There must be less than 6 other parcels between the two wetlands along the river.

Status:

1. Find and Load wetland and river data (complete - protected wetland data available but not used for development, parcel data not shared on github)
2. Create river network graph (complete)
3. Identify river nodes that touch wetlands (complete)
4. Return all possible lines (priority lines) that start and end at a wetland (In progress)
5. Intersect "priority lines" with parcel data and count parcels, returning parcels with less than 6 parcels per priority line (waiting on # 4)
6. Clean up/finalize (waiting on # 4)

CURRENT ISSUE:
  Logic of the river graph 'find_all_simple_wetland_paths' function is not finding all paths. Need to work out logic for path enumeration and make sure it is doable in P time. 
