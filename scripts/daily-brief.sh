#!/bin/bash
# Trigger the real Fly.io automation now, exactly as the schedule does, and show its state.
source "$(dirname "$0")/lib.sh"
sp automations run $COORDINATOR staff-morning-briefing
sp automations get $COORDINATOR staff-morning-briefing
