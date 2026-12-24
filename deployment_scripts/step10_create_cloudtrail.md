# Step 10: Create Dedicated CloudTrail

## Purpose
Create a dedicated AWS CloudTrail to log all API calls and events related to the FaceToHealth API for auditing, compliance, and security monitoring.

## What This Step Does
1. Creates S3 bucket for CloudTrail logs
2. Configures bucket policy for CloudTrail access
3. Creates CloudTrail with multi-region support
4. Configures event selectors for Lambda and API Gateway
5. Enables log file validation
6. Integrates with CloudWatch Logs
7. Starts logging

## Why This Step Is Important
- **Audit Trail**: Track all API calls and changes
- **Security**: Detect unauthorized access or changes
- **Compliance**: Meet regulatory requirements
- **Troubleshooting**: Investigate issues and incidents
- **Forensics**: Analyze security events
- **Governance**: Monitor resource usage and changes

## AWS Service: AWS CloudTrail

### What is CloudTrail?
AWS CloudTrail is a service that enables governance, compliance, operational auditing, and risk auditing of your AWS account. It logs, continuously monitors, and retains account activity related to actions across your AWS infrastructure.

### Key Features
- **Event History**: 90 days of management events
- **Log File Validation**: Ensures logs haven't been tampered with
- **Multi-Region**: Logs events from all regions
- **CloudWatch Integration**: Real-time monitoring
- **S3 Storage**: Long-term log retention
- **Event Selectors**: Filter specific resources

### What Gets Logged
- **Lambda**: Function invocations, configuration changes
- **API Gateway**: API calls, deployments
- **S3**: Bucket operations, object access
- **IAM**: Role assumptions, policy changes
- **CloudWatch**: Alarm changes, log operations

### Pricing
- **Management Events**: First trail free, $2.00 per 100,000 events after
- **Data Events**: $0.10 per 100,000 events
- **S3 Storage**: $0.023 per GB/month
- **Typical Cost**: ~$1-3/month for this project

## How to Run
```bash
cd facetohealth-api/deployment_scripts
chmod +x step11_create_cloudtrail.sh
./step11_create_cloudtrail.sh
```

## Configuration Options
```bash
# Custom trail name
export TRAIL_NAME="my-api-trail"
./step11_create_cloudtrail.sh

# Custom region
export AWS_REGION="us-west-2"
./step11_create_cloudtrail.sh
```

## Expected Output
```
==========================================
Step 11: Create CloudTrail
==========================================

Configuration:
  Trail Name: facetohealth-api-trail
  S3 Bucket: facetohealth-api-cloudtrail-logs-{YOUR_ACCOUNT_ID}
  Region: us-east-1

Step 1: Creating S3 bucket for CloudTrail logs...
✓ Bucket created

Step 2: Configuring bucket policy...
✓ Bucket policy configured

Step 3: Blocking public access...
✓ Public access blocked

Step 4: Creating CloudTrail...
✓ Trail created

Step 5: Configuring event selectors...
✓ Event selectors configured

Step 6: Adding tags...
✓ Tags added

Step 7: Starting CloudTrail logging...
✓ Logging started

Step 8: Setting up CloudWatch Logs integration...
✓ CloudWatch Logs integration configured

Step 9: Verifying trail status...
✓ Trail is actively logging

==========================================
Step 11 Complete
==========================================

CloudTrail Configuration:
  Trail Name: facetohealth-api-trail
  Trail ARN: arn:aws:cloudtrail:us-east-1:{YOUR_ACCOUNT_ID}:trail/facetohealth-api-trail
  S3 Bucket: s3://facetohealth-api-cloudtrail-logs-{YOUR_ACCOUNT_ID}
  CloudWatch Logs: /aws/cloudtrail/facetohealth-api-trail
  Status: Logging

What is being logged:
  ✓ All Lambda function invocations
  ✓ Lambda configuration changes
  ✓ API Gateway API calls
  ✓ S3 bucket operations
  ✓ IAM role usage
  ✓ CloudWatch operations

View logs:
  S3: aws s3 ls s3://facetohealth-api-cloudtrail-logs-{YOUR_ACCOUNT_ID}/AWSLogs/{YOUR_ACCOUNT_ID}/CloudTrail/
  CloudWatch: aws logs tail /aws/cloudtrail/facetohealth-api-trail --follow --region us-east-1

View in Console:
  https://console.aws.amazon.com/cloudtrail/home?region=us-east-1#/trails/facetohealth-api-trail

Query events:
  aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=facetohealth-api --region us-east-1
```

## What Gets Created

### S3 Bucket
- **Name**: `facetohealth-api-cloudtrail-logs-{account-id}`
- **Purpose**: Store CloudTrail log files
- **Access**: Private (CloudTrail service only)
- **Retention**: Indefinite (configure lifecycle policy if needed)

### CloudTrail
- **Name**: `facetohealth-api-trail`
- **Type**: Multi-region trail
- **Log File Validation**: Enabled
- **Event Selectors**: Lambda function specific

### CloudWatch Log Group
- **Name**: `/aws/cloudtrail/facetohealth-api-trail`
- **Purpose**: Real-time log streaming
- **Retention**: 30 days (default)

### IAM Role
- **Name**: `facetohealth-api-trail-cloudwatch-role`
- **Purpose**: Allow CloudTrail to write to CloudWatch Logs
- **Permissions**: CreateLogStream, PutLogEvents

## Event Selectors

The trail is configured to log:

### Management Events
- All management events (create, update, delete operations)
- Read and write operations

### Data Events
- Lambda function invocations for `facetohealth-api`
- Lambda configuration changes

## Verification
```bash
# Check trail status
aws cloudtrail get-trail-status --name facetohealth-api-trail --region us-east-1

# List recent events
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=facetohealth-api \
  --max-results 10 \
  --region us-east-1

# View CloudWatch logs
aws logs tail /aws/cloudtrail/facetohealth-api-trail --follow --region us-east-1

# List S3 log files
aws s3 ls s3://facetohealth-api-cloudtrail-logs-{account-id}/AWSLogs/{account-id}/CloudTrail/
```

## Querying CloudTrail Logs

### Query Recent Lambda Invocations
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceType,AttributeValue=AWS::Lambda::Function \
  --max-results 20 \
  --region us-east-1
```

### Query API Gateway Events
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceType,AttributeValue=AWS::ApiGateway::RestApi \
  --max-results 20 \
  --region us-east-1
```

### Query by User
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=Username,AttributeValue={YOUR_USERNAME} \
  --max-results 20 \
  --region us-east-1
```

### Query by Event Name
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=Invoke \
  --max-results 20 \
  --region us-east-1
```

## CloudWatch Logs Insights Queries

### Lambda Invocation Errors
```
fields @timestamp, errorCode, errorMessage, userIdentity.principalId
| filter eventName = "Invoke" and errorCode exists
| sort @timestamp desc
| limit 20
```

### API Gateway Calls
```
fields @timestamp, eventName, sourceIPAddress, userAgent
| filter eventSource = "apigateway.amazonaws.com"
| sort @timestamp desc
| limit 20
```

### Configuration Changes
```
fields @timestamp, eventName, userIdentity.principalId, requestParameters
| filter eventName like /Update|Create|Delete/
| sort @timestamp desc
| limit 20
```

## Troubleshooting

### Trail Not Logging
**Error**: `IsLogging: false`

**Solution**:
```bash
aws cloudtrail start-logging --name facetohealth-api-trail --region us-east-1
```

### S3 Bucket Permission Denied
**Error**: `Access Denied when writing to S3`

**Solution**:
- Verify bucket policy allows CloudTrail service
- Check bucket exists and is in correct region
- Re-run step 11 to recreate bucket policy

### CloudWatch Logs Not Appearing
**Error**: No logs in CloudWatch

**Solution**:
- Verify IAM role has correct permissions
- Check CloudWatch Logs integration is configured
- Wait 5-10 minutes for first logs to appear

### No Events Showing
**Error**: `lookup-events` returns empty

**Solution**:
- Wait 15 minutes for events to be indexed
- Verify trail is logging: `get-trail-status`
- Check event selectors are configured correctly

## Log File Format

CloudTrail logs are stored in JSON format:

```json
{
  "Records": [
    {
      "eventVersion": "1.08",
      "userIdentity": {
        "type": "AssumedRole",
        "principalId": "AIDAI...",
        "arn": "arn:aws:iam::{YOUR_ACCOUNT_ID}:role/facetohealth-api-role",
        "accountId": "{YOUR_ACCOUNT_ID}"
      },
      "eventTime": "2026-01-07T12:00:00Z",
      "eventSource": "lambda.amazonaws.com",
      "eventName": "Invoke",
      "awsRegion": "us-east-1",
      "sourceIPAddress": "apigateway.amazonaws.com",
      "userAgent": "apigateway.amazonaws.com",
      "requestParameters": {
        "functionName": "facetohealth-api"
      },
      "responseElements": null,
      "requestID": "abc123...",
      "eventID": "def456...",
      "resources": [
        {
          "ARN": "arn:aws:lambda:us-east-1:{YOUR_ACCOUNT_ID}:function:facetohealth-api",
          "accountId": "{YOUR_ACCOUNT_ID}",
          "type": "AWS::Lambda::Function"
        }
      ],
      "eventType": "AwsApiCall",
      "recipientAccountId": "{YOUR_ACCOUNT_ID}"
    }
  ]
}
```

## Security Best Practices

### Log File Validation
- Enabled by default
- Ensures logs haven't been tampered with
- Verify with: `aws cloudtrail validate-logs`

### S3 Bucket Security
- Public access blocked
- Bucket policy restricts access to CloudTrail service
- Consider enabling S3 bucket versioning
- Consider enabling S3 bucket encryption

### Access Control
- Use IAM policies to control who can view logs
- Use S3 bucket policies to restrict access
- Enable MFA delete on S3 bucket (optional)

### Retention
- CloudTrail stores events for 90 days by default
- S3 logs are retained indefinitely
- Configure S3 lifecycle policy for cost optimization:

```bash
aws s3api put-bucket-lifecycle-configuration \
  --bucket facetohealth-api-cloudtrail-logs-{account-id} \
  --lifecycle-configuration '{
    "Rules": [{
      "Id": "DeleteOldLogs",
      "Status": "Enabled",
      "Expiration": {"Days": 365}
    }]
  }'
```

## Compliance

CloudTrail helps meet compliance requirements for:
- **SOC 2**: Audit logging
- **PCI DSS**: Access logging
- **HIPAA**: Activity monitoring
- **GDPR**: Data access tracking
- **ISO 27001**: Security monitoring

## Cost Optimization

### Reduce Costs
1. **Event Selectors**: Only log specific resources (already configured)
2. **S3 Lifecycle**: Delete old logs after retention period
3. **CloudWatch Logs**: Reduce retention period
4. **Data Events**: Disable if not needed

### Current Configuration Cost
- Management events: Free (first trail)
- Data events (Lambda): ~$0.10 per 100,000 invocations
- S3 storage: ~$0.023 per GB/month
- CloudWatch Logs: ~$0.50 per GB ingested

**Estimated**: ~$1-3/month

## Integration with Other Services

### CloudWatch Alarms
Create alarms based on CloudTrail events:
```bash
# Alarm on unauthorized API calls
aws cloudwatch put-metric-alarm \
  --alarm-name unauthorized-api-calls \
  --metric-name UnauthorizedAPICalls \
  --namespace CloudTrailMetrics \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 1 \
  --comparison-operator GreaterThanThreshold
```

### SNS Notifications
Send notifications on specific events:
```bash
# Create SNS topic
aws sns create-topic --name cloudtrail-alerts

# Subscribe to topic
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:{YOUR_ACCOUNT_ID}:cloudtrail-alerts \
  --protocol email \
  --notification-endpoint your-email@example.com
```

### Lambda Processing
Process CloudTrail logs with Lambda:
- Trigger Lambda on S3 log file creation
- Parse and analyze events
- Send alerts or take automated actions

## What Happens Next
CloudTrail will continuously log all API calls and events. You can:
1. Query events using AWS CLI
2. View logs in CloudWatch Logs
3. Download logs from S3
4. Create CloudWatch alarms
5. Integrate with SIEM tools

## Architecture Context
```
┌─────────────────────────────────────────────────┐
│   Step 11: CloudTrail Logging                   │
│                                                  │
│   ┌──────────────────────────────────────────┐ │
│   │  AWS CloudTrail                          │ │
│   │  ├─ Logs all API calls                   │ │
│   │  ├─ Multi-region enabled                 │ │
│   │  ├─ Log file validation                  │ │
│   │  └─ Event selectors configured           │ │
│   └──────────┬───────────────────────────────┘ │
│              │                                   │
│              ├─────────────┬─────────────────┐  │
│              ▼             ▼                 ▼  │
│   ┌──────────────┐  ┌──────────┐  ┌──────────┐│
│   │  S3 Bucket   │  │CloudWatch│  │  Events  ││
│   │  (Long-term) │  │   Logs   │  │ (90 days)││
│   └──────────────┘  └──────────┘  └──────────┘│
│                                                  │
└─────────────────────────────────────────────────┘
```

## Related AWS Documentation
- [CloudTrail User Guide](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/)
- [CloudTrail Pricing](https://aws.amazon.com/cloudtrail/pricing/)
- [CloudTrail Best Practices](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/best-practices-security.html)
- [Log File Validation](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html)

## Time Required
~2 minutes

## Dependencies
- Step 1: Prerequisites verified
- Step 7: Lambda function created
- AWS CLI configured
- IAM permissions for CloudTrail

## Next Step
→ Deployment complete! All monitoring and logging configured.

## Cleanup
To delete the CloudTrail:
```bash
# Stop logging
aws cloudtrail stop-logging --name facetohealth-api-trail --region us-east-1

# Delete trail
aws cloudtrail delete-trail --name facetohealth-api-trail --region us-east-1

# Delete S3 bucket (WARNING: Deletes all logs)
aws s3 rb s3://facetohealth-api-cloudtrail-logs-{account-id} --force

# Delete CloudWatch log group
aws logs delete-log-group --log-group-name /aws/cloudtrail/facetohealth-api-trail --region us-east-1

# Delete IAM role
aws iam delete-role-policy --role-name facetohealth-api-trail-cloudwatch-role --policy-name CloudTrailCloudWatchLogsPolicy
aws iam delete-role --role-name facetohealth-api-trail-cloudwatch-role
```
