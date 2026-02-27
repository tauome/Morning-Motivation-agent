#!/usr/bin/env python3
"""
Meeting Transcript Follow-up Email Generator
Analyzes meeting transcripts and drafts follow-up emails with specific structure
"""

import os
import re
import time
import json
from datetime import datetime
from pathlib import Path
import glob

class MeetingTranscriptProcessor:
    def __init__(self):
        self.watch_folder = Path.home() / "Desktop" / "Meeting Transcripts"
        self.drafts_folder = Path.home() / "Desktop" / "Email Drafts"
        self.processed_log = Path.home() / ".meeting_transcripts_processed.json"
        
        # Create folders if they don't exist
        self.drafts_folder.mkdir(exist_ok=True)
        self.watch_folder.mkdir(exist_ok=True)
        
        # Load processed files log
        self.processed_files = self.load_processed_log()
    
    def load_processed_log(self):
        """Load list of already processed files"""
        if self.processed_log.exists():
            try:
                with open(self.processed_log, 'r') as f:
                    return set(json.load(f))
            except:
                return set()
        return set()
    
    def save_processed_log(self):
        """Save list of processed files"""
        with open(self.processed_log, 'w') as f:
            json.dump(list(self.processed_files), f)
    
    def extract_discussion_topics(self, content):
        """Extract specific discussion topics from transcript"""
        # Look for topic indicators and discussion points
        topic_patterns = [
            r'(?i)(discussed|talked about|covered|reviewed)\s*:?\s*(.+)',
            r'(?i)(main topic|focus|agenda item)\s*:?\s*(.+)',
            r'(?i)(let\'s discuss|we need to|important to note)\s*:?\s*(.+)'
        ]
        
        topics = []
        for pattern in topic_patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                topic = match[1] if isinstance(match, tuple) else match
                if len(topic.strip()) > 10 and len(topic.strip()) < 150:
                    topics.append(topic.strip())
        
        # If no specific topics found, look for key themes
        if not topics:
            # Look for the main subject - sentences that contain key business terms
            key_terms = ['product', 'roadmap', 'onboarding', 'conversion', 'user experience', 'process', 'analytics', 'feedback']
            sentences = re.split(r'[.!?]+', content)
            for sentence in sentences:
                if any(term in sentence.lower() for term in key_terms) and len(sentence.strip()) > 20:
                    return sentence.strip()
        
        # Final fallback - take first meaningful sentence
        if not topics:
            sentences = re.split(r'[.!?]+', content)[:3]
            meaningful_sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
            if meaningful_sentences:
                return meaningful_sentences[0]
        
        return topics[0] if topics else "our meeting discussion"
    
    def extract_followup_items_with_owners(self, content):
        """Extract follow-up items and who is responsible"""
        followup_items = []
        
        # Better patterns to find action items and owners
        patterns = [
            # Pattern: [Name] will [action]
            r'(?i)(\w+)\s+(will|needs? to|should)\s+(.+?)(?:\.|,|\n|$)',
            # Pattern: [action] - [Name]
            r'(?i)(.+?)\s*-\s*(\w+)(?:\.|,|\n|$)',
            # Pattern: [Name] to [action]
            r'(?i)(\w+)\s+to\s+(.+?)(?:\.|,|\n|$)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content)
            for match in matches:
                if isinstance(match, tuple) and len(match) >= 2:
                    # Try to identify which part is owner vs action
                    if len(match) == 3:
                        # Format: owner, verb, action
                        owner = match[0].strip()
                        action = match[2].strip()
                    elif len(match) == 2:
                        # Format: action, owner OR owner, action
                        part1, part2 = match
                        # Simple heuristic: if first part is a single name word, it's likely the owner
                        if len(part1.strip().split()) == 1 and part1.strip().lower() not in ['will', 'to', 'should', 'need']:
                            owner = part1.strip()
                            action = part2.strip()
                        else:
                            owner = part2.strip()
                            action = part1.strip()
                    
                    # Clean up the action item
                    action = re.sub(r'^(will|need to|should|going to)\s+', '', action, flags=re.I)
                    if len(action.strip()) > 10 and len(action.strip()) < 200:
                        followup_items.append((action.strip(), owner))
        
        # Look for explicit action items section
        action_section = re.search(r'(?i)(action items?|next steps?|follow up)[\s:]*(.*?)(?=\n\s*\n|\n\s*[A-Z]|$)', content, re.DOTALL)
        if action_section:
            items = re.findall(r'(?m)^\s*[-•*]?\s*(.+?)(?:\n|$)', action_section.group(2))
            for item in items:
                if len(item.strip()) > 10:
                    # Try to find owner in the item
                    owner_match = re.search(r'(?i)-\s*(\w+)$', item)
                    if owner_match:
                        owner = owner_match.group(1)
                        clean_item = re.sub(r'(?i)-\s*\w+$', '', item).strip()
                    else:
                        owner = "TBD"
                        clean_item = item.strip()
                    followup_items.append((clean_item, owner))
        
        # Limit to first 5 items and remove duplicates
        seen = set()
        unique_items = []
        for item, owner in followup_items:
            clean_key = f"{item.lower()}|{owner.lower()}"
            if clean_key not in seen:
                seen.add(clean_key)
                unique_items.append((item, owner))
        
        return unique_items[:5]
    
    def extract_meeting_info(self, transcript_path):
        """Extract meeting information from transcript"""
        with open(transcript_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract attendees (emails and names)
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', content)
        
        # Try to find meeting title/date from filename
        filename = transcript_path.stem
        date_match = re.search(r'(\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4})', filename)
        meeting_date = date_match.group(1) if date_match else datetime.now().strftime("%Y-%m-%d")
        
        # Extract key topics and action items
        action_items = []
        topics = []
        
        # Look for action items
        action_patterns = [
            r'(?i)(action item|action):\s*(.+)',
            r'(?i)(next step|follow up|todo):\s*(.+)',
            r'(?i)(will|need to|should)\s+(.+)'
        ]
        
        for pattern in action_patterns:
            matches = re.findall(pattern, content)
            action_items.extend([match[1] if isinstance(match, tuple) else match for match in matches])
        
        # Look for main topics (lines that start with capital letters or bullet points)
        topic_lines = re.findall(r'(?m)^(?:[-•*]\s*)?([A-Z][^.]{10,80})', content)
        topics.extend(topic_lines[:5])  # Take first 5 topics
        
        return {
            'filename': filename,
            'date': meeting_date,
            'attendees': list(set(emails)),
            'action_items': action_items[:8],  # Limit to 8 items
            'topics': topics,
            'content': content
        }
    
    def generate_followup_email(self, meeting_info):
        """Generate a follow-up email based on meeting information with specific structure"""
        
        # Extract specific discussion topics from the transcript
        discussion_topics = self.extract_discussion_topics(meeting_info['content'])
        followup_items = self.extract_followup_items_with_owners(meeting_info['content'])
        
        # Create email content with the requested structure
        email_content = f"Subject: Follow-up: {meeting_info['filename']} ({meeting_info['date']})\n\n"
        email_content += f"Hi everyone,\n\n"
        email_content += f"Thank you for the discussion of {discussion_topics if discussion_topics else 'our meeting topics'}.\n\n"
        email_content += f"**Follow-up Items:**\n"
        
        # Add follow-up items with responsible parties
        if followup_items:
            for item, owner in followup_items:
                email_content += f"• {item.strip()} - {owner}\n"
        else:
            email_content += "• Please review transcript for specific follow-up items and responsible parties\n"
        
        email_content += f"\nPlease let me know if you have any questions.\n\n"
        email_content += f"Best regards,\nTau\n"
        
        return email_content
    
    def process_new_transcripts(self):
        """Process any new transcript files"""
        transcript_files = list(self.watch_folder.glob("*.txt"))
        new_files = []
        
        for transcript_path in transcript_files:
            if str(transcript_path) not in self.processed_files:
                try:
                    print(f"Processing new transcript: {transcript_path.name}")
                    
                    # Extract meeting information
                    meeting_info = self.extract_meeting_info(transcript_path)
                    
                    # Generate follow-up email
                    email_content = self.generate_followup_email(meeting_info)
                    
                    # Save email draft
                    draft_filename = f"Follow-up_{meeting_info['filename']}_{meeting_info['date']}.txt"
                    draft_path = self.drafts_folder / draft_filename
                    
                    with open(draft_path, 'w', encoding='utf-8') as f:
                        f.write(email_content)
                    
                    # Mark as processed
                    self.processed_files.add(str(transcript_path))
                    new_files.append((transcript_path.name, draft_path.name))
                    
                    print(f"✓ Draft email created: {draft_path.name}")
                    
                except Exception as e:
                    print(f"Error processing {transcript_path.name}: {e}")
        
        # Save updated processed log
        if new_files:
            self.save_processed_log()
            print(f"\nProcessed {len(new_files)} new transcript(s)")
        
        return new_files
    
    def run_monitor(self):
        """Run the monitoring loop"""
        print("Meeting Transcript Follow-up Email Generator")
        print(f"Watching folder: {self.watch_folder}")
        print(f"Drafts will be saved to: {self.drafts_folder}")
        print("Press Ctrl+C to stop\n")
        
        while True:
            try:
                new_files = self.process_new_transcripts()
                time.sleep(30)  # Check every 30 seconds
            except KeyboardInterrupt:
                print("\nStopping monitor...")
                break
            except Exception as e:
                print(f"Error in monitor loop: {e}")
                time.sleep(30)

if __name__ == "__main__":
    processor = MeetingTranscriptProcessor()
    processor.run_monitor()