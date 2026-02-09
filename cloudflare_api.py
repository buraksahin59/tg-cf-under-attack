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
            # First, try to get zone-level rulesets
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
            
            # Get all rulesets to find the right one
            rulesets = data.get("result", [])
            
            # Log available phases for debugging
            import logging
            logger = logging.getLogger(__name__)
            available_phases = [r.get("phase") for r in rulesets if r.get("phase")]
            logger.info(f"Available ruleset phases: {available_phases}")
            
            # Try different phases that might contain custom rules
            # Priority order: custom rules, firewall, rate limiting
            target_phases = [
                "http_request_firewall_custom",
                "http_ratelimit",
                "http_request_firewall_managed",
                "http_request_main",
                "http_request_late_transform",
                "http_request_dynamic_redirect"
            ]
            
            custom_ruleset = None
            for phase in target_phases:
                for ruleset in rulesets:
                    if ruleset.get("phase") == phase:
                        custom_ruleset = ruleset
                        logger.info(f"Found ruleset with phase: {phase}")
                        break
                if custom_ruleset:
                    break
            
            # If we found a ruleset, get its detailed information
            if custom_ruleset:
                ruleset_id = custom_ruleset.get("id")
                logger.info(f"Fetching detailed rules for ruleset: {ruleset_id}")
                
                # Get detailed ruleset information including all rules
                detail_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
                detail_response = requests.get(detail_url, headers=self.headers, timeout=10)
                
                if detail_response.status_code == 200:
                    detail_data = detail_response.json()
                    if detail_data.get("success"):
                        detailed_ruleset = detail_data.get("result", {})
                        rules = detailed_ruleset.get("rules", [])
                        logger.info(f"Found {len(rules)} rules in ruleset {ruleset_id}")
                        
                        if rules:
                            return (rules, ruleset_id, None)
                        else:
                            logger.info("Ruleset exists but has no rules, trying legacy API")
                    else:
                        logger.warning(f"Failed to get detailed ruleset: {detail_data.get('errors')}")
                else:
                    logger.warning(f"Failed to get detailed ruleset: HTTP {detail_response.status_code}")
            
            # If still no rules found, try the old Firewall Rules API
            logger.info("No rules found in new API, trying legacy Firewall Rules API")
            return self._get_legacy_firewall_rules()
            
        except requests.exceptions.RequestException as e:
            return (None, None, f"Request error: {str(e)}")
    
    def _get_legacy_firewall_rules(self) -> Tuple[Optional[list], Optional[str], Optional[str]]:
        """
        Get legacy Firewall Rules (deprecated but still in use)
        
        Returns:
            Tuple of (rules: Optional[list], ruleset_id: Optional[str], error_message: Optional[str])
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            
            url = f"{self.base_url}/zones/{self.zone_id}/firewall/rules"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            logger.info(f"Legacy Firewall Rules API response status: {response.status_code}")
            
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
                return (None, None, "Failed to get legacy firewall rules")
            
            rules = data.get("result", [])
            logger.info(f"Found {len(rules)} legacy firewall rules")
            
            # Convert legacy rules to new format for compatibility
            converted_rules = []
            for rule in rules:
                converted_rule = {
                    "id": rule.get("id"),
                    "description": rule.get("description", "No description"),
                    "enabled": rule.get("paused", True) == False,  # paused is opposite of enabled
                    "action": rule.get("action", "block"),
                    "filter": rule.get("filter", {})
                }
                converted_rules.append(converted_rule)
            
            # For legacy rules, we use "legacy" as ruleset_id
            return (converted_rules, "legacy", None)
            
        except requests.exceptions.RequestException as e:
            return (None, None, f"Request error: {str(e)}")
    
    def toggle_custom_rule(self, ruleset_id: str, rule_id: str, enable: bool) -> Tuple[bool, Optional[str]]:
        """
        Enable or disable a specific custom rule
        
        Args:
            ruleset_id: The ruleset ID containing the rule (or "legacy" for old Firewall Rules)
            rule_id: The rule ID to toggle
            enable: True to enable, False to disable
            
        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            
            # Check if this is a legacy firewall rule
            if ruleset_id == "legacy":
                return self._toggle_legacy_firewall_rule(rule_id, enable)
            
            # Try PATCH method first (simpler, updates only one rule)
            patch_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}/rules/{rule_id}"
            patch_payload = {
                "enabled": enable
            }
            
            logger.info(f"Attempting PATCH to update rule {rule_id} in ruleset {ruleset_id}")
            patch_response = requests.patch(patch_url, headers=self.headers, json=patch_payload, timeout=10)
            
            if patch_response.status_code == 200:
                patch_data = patch_response.json()
                if patch_data.get("success"):
                    logger.info(f"Successfully updated rule {rule_id} via PATCH")
                    return (True, None)
                else:
                    errors = patch_data.get("errors", [])
                    error_msg = errors[0].get("message", "Unknown error") if errors else "Failed to update"
                    logger.warning(f"PATCH failed with success=false: {error_msg}")
            else:
                logger.warning(f"PATCH method failed with status {patch_response.status_code}, trying PUT method")
            
            # If PATCH fails, fall back to PUT method (update entire ruleset)
            logger.info(f"Fetching complete ruleset {ruleset_id} for PUT update")
            get_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
            get_response = requests.get(get_url, headers=self.headers, timeout=10)
            
            if get_response.status_code != 200:
                return (False, f"Failed to get ruleset: {get_response.status_code}")
            
            get_data = get_response.json()
            if not get_data.get("success"):
                return (False, "Failed to get ruleset")
            
            ruleset = get_data.get("result", {})
            rules = ruleset.get("rules", [])
            
            logger.info(f"Got {len(rules)} rules from ruleset")
            
            # Find and update the specific rule
            rule_found = False
            updated_rules = []
            
            for rule in rules:
                if rule.get("id") == rule_id:
                    rule_found = True
                    # Update the enabled status
                    rule["enabled"] = enable
                    logger.info(f"Found and updated rule {rule_id}, setting enabled={enable}")
                updated_rules.append(rule)
            
            if not rule_found:
                logger.error(f"Rule {rule_id} not found in ruleset")
                return (False, "Rule not found")
            
            # Update the ruleset with the modified rules via PUT
            put_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
            put_payload = {
                "rules": updated_rules
            }
            
            logger.info(f"Sending PUT request to update ruleset")
            put_response = requests.put(put_url, headers=self.headers, json=put_payload, timeout=10)
            
            logger.info(f"PUT response status: {put_response.status_code}")
            
            if put_response.status_code == 200:
                put_data = put_response.json()
                if put_data.get("success"):
                    logger.info(f"Successfully updated rule {rule_id} via PUT")
                    return (True, None)
                else:
                    errors = put_data.get("errors", [])
                    error_msg = errors[0].get("message", "Unknown error") if errors else "Failed to update"
                    logger.error(f"PUT failed: {error_msg}, errors: {errors}")
                    return (False, error_msg)
            else:
                error_msg = f"API Error: {put_response.status_code}"
                try:
                    error_data = put_response.json()
                    logger.error(f"PUT error response: {error_data}")
                    if error_data.get("errors"):
                        error_details = error_data["errors"][0]
                        error_msg = f"{error_details.get('message', 'Unknown error')}"
                except:
                    pass
                return (False, error_msg)
                
        except requests.exceptions.RequestException as e:
            return (False, f"Request error: {str(e)}")
    
    def _toggle_legacy_firewall_rule(self, rule_id: str, enable: bool) -> Tuple[bool, Optional[str]]:
        """
        Toggle legacy Firewall Rule (paused status)
        
        Args:
            rule_id: The rule ID to toggle
            enable: True to enable (unpause), False to disable (pause)
            
        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            
            url = f"{self.base_url}/zones/{self.zone_id}/firewall/rules/{rule_id}"
            
            # In legacy API, "paused" is the opposite of "enabled"
            payload = {
                "paused": not enable
            }
            
            logger.info(f"Updating legacy firewall rule {rule_id} with paused={not enable}")
            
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
                error_msg = f"API Error: {response.status_code}"
                try:
                    error_data = response.json()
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
            
            # Try REST API first (simpler and more widely available)
            rest_url = f"{self.base_url}/zones/{self.zone_id}/firewall/events"
            params = {
                "since": start_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "until": end_time.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "per_page": 1,
                "page": 1
            }
            
            # Add rule_id filter if available
            # Note: The REST API might not support filtering by rule_id directly
            
            try:
                response = requests.get(rest_url, headers=self.headers, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("success"):
                        # Get total count from result_info
                        result_info = data.get("result_info", {})
                        total_count = result_info.get("total_count", 0)
                        
                        # This gives us total events, not per-rule
                        # For per-rule count, we'd need GraphQL or iterate through all events
                        # For now, return None to indicate we can't get per-rule stats via REST
                        pass
            except:
                pass
            
            # Try GraphQL API for per-rule analytics
            graphql_url = "https://api.cloudflare.com/client/v4/graphql"
            
            since = start_time.strftime('%Y-%m-%dT%H:%M:%SZ')
            until = end_time.strftime('%Y-%m-%dT%H:%M:%SZ')
            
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


    def get_available_rulesets_info(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Get diagnostic information about available rulesets
        
        Returns:
            Tuple of (info_message: Optional[str], error_message: Optional[str])
        """
        try:
            url = f"{self.base_url}/zones/{self.zone_id}/rulesets"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code != 200:
                return (None, f"API Error: {response.status_code}")
            
            data = response.json()
            if not data.get("success"):
                return (None, "Failed to get rulesets")
            
            rulesets = data.get("result", [])
            
            info_lines = ["📋 Available Rulesets:\n"]
            
            if not rulesets:
                info_lines.append("No rulesets found via new API.")
                info_lines.append("\nChecking legacy Firewall Rules...")
                
                # Check legacy API
                legacy_url = f"{self.base_url}/zones/{self.zone_id}/firewall/rules"
                legacy_response = requests.get(legacy_url, headers=self.headers, timeout=10)
                
                if legacy_response.status_code == 200:
                    legacy_data = legacy_response.json()
                    if legacy_data.get("success"):
                        legacy_rules = legacy_data.get("result", [])
                        info_lines.append(f"✅ Found {len(legacy_rules)} legacy Firewall Rules")
                    else:
                        info_lines.append("❌ No legacy Firewall Rules found")
                else:
                    info_lines.append(f"❌ Legacy API error: {legacy_response.status_code}")
            else:
                for ruleset in rulesets:
                    phase = ruleset.get("phase", "unknown")
                    ruleset_id = ruleset.get("id", "")
                    name = ruleset.get("name", "unnamed")
                    summary_rules_count = len(ruleset.get("rules", []))
                    
                    # Get detailed rule count
                    detail_url = f"{self.base_url}/zones/{self.zone_id}/rulesets/{ruleset_id}"
                    detail_response = requests.get(detail_url, headers=self.headers, timeout=10)
                    
                    actual_rules_count = summary_rules_count
                    if detail_response.status_code == 200:
                        detail_data = detail_response.json()
                        if detail_data.get("success"):
                            detailed_ruleset = detail_data.get("result", {})
                            actual_rules_count = len(detailed_ruleset.get("rules", []))
                    
                    info_lines.append(f"• {phase}")
                    info_lines.append(f"  ID: {ruleset_id[:8]}...")
                    info_lines.append(f"  Name: {name}")
                    info_lines.append(f"  Rules (summary): {summary_rules_count}")
                    info_lines.append(f"  Rules (actual): {actual_rules_count}\n")
            
            return ("\n".join(info_lines), None)
            
        except requests.exceptions.RequestException as e:
            return (None, f"Request error: {str(e)}")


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
