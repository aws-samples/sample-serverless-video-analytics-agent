#!/usr/bin/env python3
"""
Test script for AWS Bedrock Agent Core - FaceToHealth API
"""
import boto3
import sys
import json
from datetime import datetime

# Agent Configuration
AGENT_ID = 'hosted_agent_face2health-Fg4NcCAM46'
AGENT_ALIAS_ID = 'DEFAULT'
REGION = 'us-east-1'

def invoke_agent(input_text, session_id=None):
    """
    Invoke the FaceToHealth agent
    
    Args:
        input_text: The user's input/question
        session_id: Optional session ID for conversation continuity
    
    Returns:
        dict: Response from the agent
    """
    client = boto3.client('bedrock-agent-runtime', region_name=REGION)
    
    if not session_id:
        session_id = f"test-session-{int(datetime.now().timestamp())}"
    
    print(f"\n{'='*60}")
    print(f"🤖 Invoking FaceToHealth Agent")
    print(f"{'='*60}")
    print(f"Input: {input_text}")
    print(f"Session ID: {session_id}")
    print(f"Agent ID: {AGENT_ID}")
    print(f"{'='*60}\n")
    
    try:
        response = client.invoke_agent(
            agentId=AGENT_ID,
            agentAliasId=AGENT_ALIAS_ID,
            sessionId=session_id,
            inputText=input_text
        )
        
        # Process the streaming response
        event_stream = response['completion']
        
        print("📝 Agent Response:")
        print("-" * 60)
        
        full_response = ""
        for event in event_stream:
            if 'chunk' in event:
                chunk = event['chunk']
                if 'bytes' in chunk:
                    text = chunk['bytes'].decode('utf-8')
                    full_response += text
                    print(text, end='', flush=True)
        
        print("\n" + "-" * 60)
        print("✅ Success!")
        print(f"{'='*60}\n")
        
        return {
            'success': True,
            'response': full_response,
            'session_id': session_id
        }
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        print(f"{'='*60}\n")
        return {
            'success': False,
            'error': str(e)
        }


def test_scenarios():
    """Run multiple test scenarios"""
    
    scenarios = [
        {
            'name': 'Health Check',
            'input': 'health check'
        },
        {
            'name': 'Capabilities Query',
            'input': 'What can you help me with?'
        },
        {
            'name': 'API Information',
            'input': 'Tell me about your features and capabilities'
        },
        {
            'name': 'Video Analysis Query',
            'input': 'How do I analyze a health video?'
        }
    ]
    
    print("\n" + "="*60)
    print("🧪 Running Test Scenarios")
    print("="*60)
    
    results = []
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n📋 Test {i}/{len(scenarios)}: {scenario['name']}")
        result = invoke_agent(scenario['input'])
        results.append({
            'scenario': scenario['name'],
            'success': result['success']
        })
        
        # Wait a bit between tests
        import time
        time.sleep(2)
    
    # Summary
    print("\n" + "="*60)
    print("📊 Test Summary")
    print("="*60)
    
    passed = sum(1 for r in results if r['success'])
    total = len(results)
    
    for result in results:
        status = "✅" if result['success'] else "❌"
        print(f"{status} {result['scenario']}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print("="*60 + "\n")


def interactive_mode():
    """Interactive mode for testing"""
    print("\n" + "="*60)
    print("💬 Interactive Mode")
    print("="*60)
    print("Type your questions (or 'quit' to exit)")
    print("="*60 + "\n")
    
    session_id = f"interactive-{int(datetime.now().timestamp())}"
    
    while True:
        try:
            user_input = input("\n🧑 You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!\n")
                break
            
            invoke_agent(user_input, session_id)
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")


def main():
    """Main function"""
    print("\n" + "="*60)
    print("🏥 FaceToHealth Agent - Test Script")
    print("="*60)
    print(f"Agent ID: {AGENT_ID}")
    print(f"Region: {REGION}")
    print("="*60)
    
    if len(sys.argv) > 1:
        # Command line mode
        if sys.argv[1] == '--test':
            test_scenarios()
        elif sys.argv[1] == '--interactive' or sys.argv[1] == '-i':
            interactive_mode()
        else:
            # Single query mode
            input_text = ' '.join(sys.argv[1:])
            invoke_agent(input_text)
    else:
        # Show usage
        print("\nUsage:")
        print("  python3 test_agent_endpoint.py 'Your question here'")
        print("  python3 test_agent_endpoint.py --test")
        print("  python3 test_agent_endpoint.py --interactive")
        print("\nExamples:")
        print("  python3 test_agent_endpoint.py 'What can you do?'")
        print("  python3 test_agent_endpoint.py --test")
        print("  python3 test_agent_endpoint.py -i")
        print("\n" + "="*60 + "\n")
        
        # Run a default test
        print("Running default test...\n")
        invoke_agent("What can you help me with?")


if __name__ == "__main__":
    main()
