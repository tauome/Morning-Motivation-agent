#!/bin/bash

# Meeting Transcript Processor Control Script
# Usage: ./meeting_processor_control.sh [start|stop|status|test]

SERVICE_NAME="com.openclaw.meeting-transcript-processor"
PLIST_PATH="$HOME/Library/LaunchAgents/${SERVICE_NAME}.plist"
SCRIPT_PATH="/Users/tau/.openclaw/workspace/meeting_followup_processor.py"

case "$1" in
    start)
        echo "Starting Meeting Transcript Processor..."
        launchctl load "$PLIST_PATH"
        echo "✓ Service started. Monitoring /Desktop/Meeting Transcripts/"
        echo "  Draft emails will be saved to /Desktop/Email Drafts/"
        ;;
    
    stop)
        echo "Stopping Meeting Transcript Processor..."
        launchctl unload "$PLIST_PATH" 2>/dev/null
        echo "✓ Service stopped"
        ;;
    
    status)
        if launchctl list | grep -q "$SERVICE_NAME"; then
            echo "✓ Meeting Transcript Processor is running"
            echo "  Monitoring: $HOME/Desktop/Meeting Transcripts"
            echo "  Drafts folder: $HOME/Desktop/Email Drafts"
            echo ""
            echo "Recent log entries:"
            tail -10 /tmp/meeting-processor.log 2>/dev/null || echo "No recent logs"
        else
            echo "✗ Meeting Transcript Processor is not running"
            echo "  Run: $0 start"
        fi
        ;;
    
    test)
        echo "Testing transcript processor..."
        python3 "$SCRIPT_PATH" --test-mode
        ;;
    
    restart)
        $0 stop
        sleep 2
        $0 start
        ;;
    
    *)
        echo "Usage: $0 {start|stop|status|restart|test}"
        echo ""
        echo "This service monitors your Meeting Transcripts folder and automatically"
        echo "creates follow-up email drafts when new transcripts are added."
        echo ""
        echo "Setup:"
        echo "  1. Place meeting transcripts in: $HOME/Desktop/Meeting Transcripts/"
        echo "  2. Check email drafts in: $HOME/Desktop/Email Drafts/"
        echo "  3. Review and send drafts as needed"
        exit 1
        ;;
esac