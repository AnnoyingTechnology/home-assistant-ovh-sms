# OVH SMS for Home Assistant

Send SMS notifications through your OVH SMS service directly from Home Assistant.

## Installation

### HACS (Recommended)
1. Add this repository to HACS as a custom repository
2. Install "OVH SMS" from HACS
3. Restart Home Assistant

### Manual Installation
1. Copy the `ovh_sms` folder to your `custom_components` directory
2. Restart Home Assistant

## Requirements

- An OVH account with SMS service activated
- OVH API credentials (application key, secret, consumer key) with correct permissions
- Python `ovh` library (automatically installed)

## Configuration

Add to your `configuration.yaml`:

```yaml
notify:
  - platform: ovh_sms
    name: ovh_sms
    endpoint: ovh-eu
    application_key: YOUR_APP_KEY
    application_secret: YOUR_APP_SECRET
    consumer_key: YOUR_CONSUMER_KEY
    service_name: sms-XXXXXX-X
    sender: "HomeAssistant"
    default_recipients:
      - "+33600000001"
      - "+33600000002"
    nostop: true
    validity_period: 2880
```

### Configuration Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `endpoint` | Yes | - | OVH API endpoint (`ovh-eu`, `ovh-us`, `ovh-ca`, `soyoustart-eu`, `soyoustart-ca`, `kimsufi-eu`, `kimsufi-ca`) |
| `application_key` | Yes | - | Your OVH application key |
| `application_secret` | Yes | - | Your OVH application secret |
| `consumer_key` | Yes | - | Your OVH consumer key |
| `service_name` | Yes | - | Your SMS service name (e.g., `sms-XXXXXX-X`) |
| `name` | No | `ovh_sms` | Name for the notification service |
| `sender` | No | - | SMS sender name/number - must be validated/approved by OVH |
| `default_recipients` | No | `[]` | Default phone numbers to send to |
| `nostop` | No | `false` | Disable STOP clause in SMS |
| `validity_period` | No | `2880` | Message validity in minutes (1-2880) |

## Getting OVH API Credentials

1. Go to [OVH API credentials page](https://eu.api.ovh.com/createToken/index.cgi?GET=/sms/&GET=/sms/*/jobs&POST=/sms/*/jobs)
2. Fill in your application details
3. Set rights to `GET /sms/`, `GET /sms/*`, `POST /sms/*/jobs`
4. Generate your credentials (optionally resitrict per IP)

## Usage

### Basic Usage
```yaml
service: notify.ovh_sms
data:
  message: "Hello from Home Assistant!"
```

### With Specific Recipients
```yaml
service: notify.ovh_sms
data:
  message: "Alert: Motion detected!"
  target: "+33612345678"
```

### Multiple Recipients
```yaml
service: notify.ovh_sms
data:
  message: "System notification"
  target:
    - "+33612345678"
    - "+33687654321"
```
