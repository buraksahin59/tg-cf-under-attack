"""
Cloudflare API module for managing Under Attack mode
"""
import requests
import json
import os
from typing import Dict, Optional, Tuple
from datetime import datetime


class CloudflareAPI:
    """Handles Cloudflare API operations for domain management"""
    
    def __init__(self, zone_id: str, global_api_key: str, email: str):
        """
        Initialize Cloudflare API client using Global API Key authentication
        
        Args:
            zone_id: Cloudflare Zone ID
            global_api_key: Cloudflare Global API Key (from https://dash.cloudflare.com/profile/api-tokens)
            email: Cloudflare account email
        """
        self.zone_id = zone_id
        self.global_api_key = global_api_key
        self.email = email
        self.base_url = "https://api.cloudflare.com/client/v4"
        # Global API Key authentication uses X-Auth-Email and X-Auth-Key headers
        self.headers = {
            "X-Auth-Email": email,
            "X-Auth-Key": global_api_key,
            "Content-Type": "application/json"
        }
    
    def get_security_level(self) -> Tuple[bool, Optional[str]]:
        """
        Get current security level (Under Attack mode status)
        
        Returns:
            Tuple of (is_under_attack: bool, error_message: Optional[str])
        """
        # #region agent log
        log_path = "/Users/buraksahin/Projects/tg-cf-under-attack/.cursor/debug.log"
        try:
            with open(log_path, 'a', encoding='utf-8') as f:
                log_entry = {
                    "sessionId": "debug-session",
                    "runId": "run1",
                    "hypothesisId": "A",
                    "location": "cloudflare_api.py:31",
                    "message": "get_security_level entry",
                    "data": {
                        "zone_id": self.zone_id,
                        "email": self.email,
                        "api_key_length": len(self.global_api_key) if self.global_api_key else 0,
                        "url": f"{self.base_url}/zones/{self.zone_id}/settings/security_level"
                    },
                    "timestamp": int(datetime.now().timestamp() * 1000)
                }
                f.write(json.dumps(log_entry) + "\n")
        except Exception:
            pass
        # #endregion
        
        try:
            url = f"{self.base_url}/zones/{self.zone_id}/settings/security_level"
            
            # #region agent log
            try:
                with open(log_path, 'a', encoding='utf-8') as f:
                    log_entry = {
                        "sessionId": "debug-session",
                        "runId": "run1",
                        "hypothesisId": "B",
                        "location": "cloudflare_api.py:55",
                        "message": "Before API request",
                        "data": {
                            "url": url,
                            "headers_keys": list(self.headers.keys()),
                            "has_email": bool(self.headers.get("X-Auth-Email")),
                            "has_api_key": bool(self.headers.get("X-Auth-Key"))
                        },
                        "timestamp": int(datetime.now().timestamp() * 1000)
                    }
                    f.write(json.dumps(log_entry) + "\n")
            except Exception:
                pass
            # #endregion
            
            response = requests.get(url, headers=self.headers, timeout=10)
            
            # #region agent log
            try:
                response_data = None
                try:
                    response_data = response.json()
                except:
                    response_data = {"raw_text": response.text[:500]}
                
                with open(log_path, 'a', encoding='utf-8') as f:
                    log_entry = {
                        "sessionId": "debug-session",
                        "runId": "run1",
                        "hypothesisId": "C",
                        "location": "cloudflare_api.py:75",
                        "message": "After API response",
                        "data": {
                            "status_code": response.status_code,
                            "response_success": response_data.get("success") if isinstance(response_data, dict) else None,
                            "response_errors": response_data.get("errors") if isinstance(response_data, dict) else None,
                            "response_messages": response_data.get("messages") if isinstance(response_data, dict) else None,
                            "response_result": str(response_data.get("result"))[:200] if isinstance(response_data, dict) else None,
                            "response_text_preview": str(response_data)[:500] if response_data else response.text[:500]
                        },
                        "timestamp": int(datetime.now().timestamp() * 1000)
                    }
                    f.write(json.dumps(log_entry) + "\n")
            except Exception:
                pass
            # #endregion
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    security_level = data.get("result", {}).get("value", "")
                    # "under_attack" means Under Attack mode is ON
                    is_under_attack = security_level == "under_attack"
                    
                    # #region agent log
                    try:
                        with open(log_path, 'a', encoding='utf-8') as f:
                            log_entry = {
                                "sessionId": "debug-session",
                                "runId": "run1",
                                "hypothesisId": "D",
                                "location": "cloudflare_api.py:95",
                                "message": "Success response",
                                "data": {
                                    "security_level": security_level,
                                    "is_under_attack": is_under_attack
                                },
                                "timestamp": int(datetime.now().timestamp() * 1000)
                            }
                            f.write(json.dumps(log_entry) + "\n")
                    except Exception:
                        pass
                    # #endregion
                    
                    return (is_under_attack, None)
                else:
                    # #region agent log
                    try:
                        with open(log_path, 'a', encoding='utf-8') as f:
                            log_entry = {
                                "sessionId": "debug-session",
                                "runId": "run1",
                                "hypothesisId": "E",
                                "location": "cloudflare_api.py:110",
                                "message": "API returned success=false",
                                "data": {
                                    "response_data": data
                                },
                                "timestamp": int(datetime.now().timestamp() * 1000)
                            }
                            f.write(json.dumps(log_entry) + "\n")
                    except Exception:
                        pass
                    # #endregion
                    
                    return (False, "Failed to get security level")
            else:
                # #region agent log
                try:
                    error_data = None
                    try:
                        error_data = response.json()
                    except:
                        error_data = {"raw_text": response.text}
                    
                    with open(log_path, 'a', encoding='utf-8') as f:
                        log_entry = {
                            "sessionId": "debug-session",
                            "runId": "run1",
                            "hypothesisId": "F",
                            "location": "cloudflare_api.py:130",
                            "message": "Non-200 status code",
                            "data": {
                                "status_code": response.status_code,
                                "error_response": error_data,
                                "response_headers": dict(response.headers)
                            },
                            "timestamp": int(datetime.now().timestamp() * 1000)
                        }
                        f.write(json.dumps(log_entry) + "\n")
                except Exception:
                    pass
                # #endregion
                
                # Extract detailed error message from response
                error_msg = f"API Error: {response.status_code}"
                try:
                    error_data = response.json()
                    if error_data.get("errors"):
                        error_details = error_data["errors"][0]
                        error_msg = f"API Error {response.status_code}: {error_details.get('message', 'Unknown error')} (Code: {error_details.get('code', 'N/A')})"
                except:
                    pass
                
                return (False, error_msg)
                
        except requests.exceptions.RequestException as e:
            # #region agent log
            try:
                with open(log_path, 'a', encoding='utf-8') as f:
                    log_entry = {
                        "sessionId": "debug-session",
                        "runId": "run1",
                        "hypothesisId": "G",
                        "location": "cloudflare_api.py:155",
                        "message": "Request exception",
                        "data": {
                            "exception_type": type(e).__name__,
                            "exception_message": str(e)
                        },
                        "timestamp": int(datetime.now().timestamp() * 1000)
                    }
                    f.write(json.dumps(log_entry) + "\n")
            except Exception:
                pass
            # #endregion
            
            return (False, f"Request error: {str(e)}")
    
    def set_under_attack_mode(self, enable: bool) -> Tuple[bool, Optional[str]]:
        """
        Enable or disable Under Attack mode
        
        Args:
            enable: True to enable Under Attack mode, False to disable
            
        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            url = f"{self.base_url}/zones/{self.zone_id}/settings/security_level"
            security_level = "under_attack" if enable else "high"
            
            payload = {"value": security_level}
            response = requests.patch(url, headers=self.headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    return (True, None)
                else:
                    errors = data.get("errors", [])
                    error_msg = errors[0].get("message", "Unknown error") if errors else "Failed to update"
                    return (False, error_msg)
            else:
                # Extract detailed error message from response
                error_msg = f"API Error: {response.status_code}"
                try:
                    error_data = response.json()
                    if error_data.get("errors"):
                        error_details = error_data["errors"][0]
                        error_msg = f"API Error {response.status_code}: {error_details.get('message', 'Unknown error')} (Code: {error_details.get('code', 'N/A')})"
                except:
                    pass
                
                return (False, error_msg)
                
        except requests.exceptions.RequestException as e:
            return (False, f"Request error: {str(e)}")
    
    def get_custom_rules(self) -> Tuple[Optional[list], Optional[str], Optional[str]]:
        """
        Get WAF Custom Rules (Firewall Rules)
        
        Returns:
            Tuple of (rules: Optional[list], ruleset_id: Optional[str], error_message: Optional[str])
        """
        try:
            # First, get all rulesets for the zone
            url = f"{self.base_url}/zones/{self.zone_id}/rulesets"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                error_msg = f"API Error: {response.status_code}"
                try:
                    error_data = response.json()
                    if error_data.get("errors"):
                        error_details = error_data["errors"][0]
                        error_msg = f"API Error {response.status_code}: {error_details.get('message', 'Unknown error')}"
                except:
                    pass
                return (None, None, error_msg)
            
            data = response.json()
            if not data.get("success"):
                return (None, None, "Failed to get rulesets")
            
            # Find the custom firewall ruleset (phase: http_request_firewall_custom)
            rulesets = data.get("result", [])
            custom_ruleset = None
            
            for ruleset in rulesets:
                if ruleset.get("phase") == "http_request_firewall_custom":
                    custom_ruleset = ruleset
                    break
            
            if not custom_ruleset:
                return ([], None, None)  # No custom rules configured
            
            ruleset_id = custom_ruleset.get("id")
            rules = custom_ruleset.get("rules", [])
            
            return (rules, ruleset_id, None)
            
        except requests.exceptions.RequestException as e:
            return (None, None, f"Request error: {str(e)}")
    
    def toggle_custom_rule(self, ruleset_id: str, rule_id: str, enable: bool) -> Tuple[bool, Optional[str]]:
        """
        Enable or disable a specific custom rule
        
        Args:
            ruleset_id: The ruleset ID containing the rule
            rule_id: The rule ID to toggle
            enable: True to enable, False to disable
            
        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            # First, get the complete ruleset
            url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                return (False, f"Failed to get ruleset: {response.status_code}")
            
            data = response.json()
            if not data.get("success"):
                return (False, "Failed to get ruleset")
            
            ruleset = data.get("result", {})
            rules = ruleset.get("rules", [])
            
            # Find and update the specific rule
            rule_found = False
            updated_rules = []
            
            for rule in rules:
                if rule.get("id") == rule_id:
                    rule_found = True
                    # Update the enabled status
                    rule["enabled"] = enable
                updated_rules.append(rule)
            
            if not rule_found:
                return (False, "Rule not found")
            
            # Update the ruleset with the modified rules
            update_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
            payload = {
                "rules": updated_rules
            }
            
            update_response = requests.put(update_url, headers=self.headers, json=payload, timeout=10)
            
            if update_response.status_code == 200:
                update_data = update_response.json()
                if update_data.get("success"):
                    return (True, None)
                else:
                    errors = update_data.get("errors", [])
                    error_msg = errors[0].get("message", "Unknown error") if errors else "Failed to update"
                    return (False, error_msg)
            else:
                error_msg = f"API Error: {update_response.status_code}"
                try:
                    error_data = update_response.json()
                    if error_data.get("errors"):
                        error_details = error_data["errors"][0]
                        error_msg = f"{error_details.get('message', 'Unknown error')}"
                except:
                    pass
                return (False, error_msg)
                
        except requests.exceptions.RequestException as e:
            return (False, f"Request error: {str(e)}")
    
    def get_firewall_events_last_24h(self, rule_id: str) -> Tuple[Optional[int], Optional[str]]:
        """
        Get the number of firewall events in the last 24 hours for a specific rule
        
        Args:
            rule_id: The rule ID to get events for
            
        Returns:
            Tuple of (event_count: Optional[int], error_message: Optional[str])
        """
        try:
            from datetime import timedelta
            
            # Calculate time range (last 24 hours)
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=24)
            
            # Format dates in ISO 8601 format
            since = start_time.strftime('%Y-%m-%dT%H:%M:%SZ')
            until = end_time.strftime('%Y-%m-%dT%H:%M:%SZ')
            
            # Use GraphQL API for analytics
            graphql_url = "https://api.cloudflare.com/client/v4/graphql"
            
            query = """
            query GetFirewallEvents($zoneTag: string, $since: string, $until: string, $ruleId: string) {
              viewer {
                zones(filter: {zoneTag: $zoneTag}) {
                  firewallEventsAdaptive(
                    filter: {
                      datetime_geq: $since
                      datetime_leq: $until
                      ruleId: $ruleId
                    }
                    limit: 1
                  ) {
                    count
                  }
                }
              }
            }
            """
            
            variables = {
                "zoneTag": self.zone_id,
                "since": since,
                "until": until,
                "ruleId": rule_id
            }
            
            payload = {
                "query": query,
                "variables": variables
            }
            
            response = requests.post(graphql_url, headers=self.headers, json=payload, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check for GraphQL errors
                if "errors" in data:
                    # GraphQL API might not be available for all plans
                    return (None, None)  # Return None to indicate unavailable
                
                try:
                    count = data["data"]["viewer"]["zones"][0]["firewallEventsAdaptive"][0]["count"]
                    return (count, None)
                except (KeyError, IndexError, TypeError):
                    # Data structure not as expected, likely no events
                    return (0, None)
            else:
                # Analytics might not be available for all plans
                return (None, None)
                
        except Exception as e:
            # Return None instead of error for analytics (it's optional)
            return (None, None)


def load_domains_config(config_path: str = "config.json") -> Dict:
    """
    Load domains configuration from JSON file
    
    Args:
        config_path: Path to config.json file
        
    Returns:
        Dictionary containing configuration
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {config_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in config file: {e}")
