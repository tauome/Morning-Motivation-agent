#!/bin/bash

# Meeting Transcript Follow-up Email Generator
# Monitors /Desktop/Meeting Transcripts for new .txt files and drafts follow-up emails

WATCH_FOLDER="$HOME/Desktop/Meeting Transcripts"
PROCESSED_LOG="$HOME/.meeting_transcripts_processed.log"
DRAFTS_FOLDER="$HOME/Desktop/Email Drafts"

# Create drafts folder if it doesn't exist
mkdir -p "$DRAFTS_FOLDER"

# Function to extract attendee emails from transcript
extract_attendees() {
    local transcript_file="$1"
    # Look for email patterns and common attendee indicators
    grep -oE '[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}' "$transcript_file" | sort -u
}

# Function to extract meeting title/date
extract_meeting_info() {
    local transcript_file="$1"
    local filename=$(basename "$transcript_file" .txt)
    
    # Try to extract date from filename or content
    local date_extracted=$(echo "$filename" | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' || echo "")
    if [[ -z "$date_extracted" ]]; then
        date_extracted=$(date "+%Y-%m-%d")
    fi
    
    echo "$filename|$date_extracted"
}

# Function to generate follow-up email
generate_followup_email() {
    local transcript_file="$1"
    local attendees=$(extract_attendees "$transcript_file")
    local meeting_info=$(extract_meeting_info "$transcript_file")
    local meeting_title=$(echo "$meeting_info" | cut -d'|' -f1)
    local meeting_date=$(echo "$meeting_info" | cut -d'|' -f2)
    
    # Extract key topics and action items (basic implementation)
    local key_topics=$(grep -i -E "(action item|next step|follow up|todo|task)" "$transcript_file" | head -5)
    
    # Create email draft
    local draft_file="$DRAFTS_FOLDER/Follow-up_${meeting_title}_${meeting_date}.txt"
    
    cat > "$draft_file" << EOF
Subject: Follow-up: $meeting_title ($meeting_date)

Hi everyone,

Thank you for a productive meeting on $meeting_date. I wanted to follow up on our discussion and summarize the key points we covered.

**Meeting Summary:**
$(grep -A 3 -B 3 -i "agenda\|objective\|goal" "$transcript_file" 2>/dev/null || echo "Please review the attached transcript for detailed discussion points.")

**Key Discussion Points:**
$(grep -A 2 -B 2 -i "discussed\|covered\|reviewed" "$transcript_file" 2>/dev/null | head -10 || echo "- [Please add key discussion points from transcript]")

**Next Steps & Action Items:**
$(if [[ -n "$key_topics" ]]; then echo "$key_topics"; else echo "- [Please review transcript and add specific action items]"; fi)

**Follow-up Actions:**
- [ ] Review attached transcript for any missed details
- [ ] Schedule any necessary follow-up meetings
- [ ] Complete assigned action items by agreed deadlines

Please let me know if you have any questions or if I missed anything important from our discussion.

Looking forward to our continued collaboration!

Best regards,
Tau

---
Attendees: $(echo "$attendees" | tr '\n' ', ' | sed 's/, $//')
Meeting Date: $meeting_date
Transcript: $(basename "$transcript_file")
EOF

    echo "$draft_file"
}

# Main monitoring loop
echo "Starting meeting transcript monitor..."
echo "Watching folder: $WATCH_FOLDER"
echo "Drafts will be saved to: $DRAFTS_FOLDER"

# Create log file if it doesn't exist
touch "$PROCESSED_LOG"

while true; do
    # Find new .txt files that haven't been processed
    find "$WATCH_FOLDER" -name "*.txt" -type f | while read -r transcript_file; do
        if ! grep -q "$transcript_file" "$PROCESSED_LOG"; then
            echo "Processing new transcript: $(basename "$transcript_file")"
            
            # Generate follow-up email
            draft_file=$(generate_followup_email "$transcript_file")
            
            if [[ -f "$draft_file" ]]; then
                echo "✓ Draft email created: $(basename "$draft_file")"
                echo "  Location: $draft_file"
                
                # Add to processed log
                echo "$transcript_file" >> "$PROCESSED_LOG"
                
                # Optional: Send notification (can be enabled later)
                # osascript -e "display notification \"New follow-up email drafted for $(basename "$transcript_file")\" with title \"Meeting Transcript Processed\""
            fi
        fi
    done
    
    # Wait before checking again (30 seconds)
    sleep 30
done