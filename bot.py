"""
Telegram bot for managing Cloudflare Under Attack mode
"""
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from cloudflare_api import CloudflareAPI, load_domains_config

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class TelegramBot:
    """Main Telegram bot class"""
    
    def __init__(self, token: str, config_path: str = "config.json"):
        """
        Initialize the bot
        
        Args:
            token: Telegram bot token
            config_path: Path to config.json file
        """
        self.token = token
        self.config = load_domains_config(config_path)
        self.domains = self.config.get("domains", [])
        self.telegram_chat_id = self.config.get("telegram_chat_id")
        
        # Get auto-disable minutes from environment variable (default: 120 minutes = 2 hours)
        auto_disable_minutes = os.getenv("AUTO_DISABLE_MINUTES", "120")
        try:
            self.auto_disable_minutes = int(auto_disable_minutes)
            if self.auto_disable_minutes <= 0:
                logger.warning(f"Invalid AUTO_DISABLE_MINUTES value: {auto_disable_minutes}, using default 120 minutes")
                self.auto_disable_minutes = 120
        except ValueError:
            logger.warning(f"Invalid AUTO_DISABLE_MINUTES value: {auto_disable_minutes}, using default 120 minutes")
            self.auto_disable_minutes = 120
        
        logger.info(f"Auto-disable timeout set to {self.auto_disable_minutes} minutes")
        
        # Initialize scheduler for auto-disable jobs
        # Scheduler will use the same event loop as the Telegram bot
        self.scheduler = AsyncIOScheduler()
        self.active_jobs: Dict[str, str] = {}  # domain_name -> job_id mapping
        
        # Create application
        self.application = Application.builder().token(token).build()
        self.bot = None  # Will be set when application starts
        
        # Register handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("menu", self.show_domains_menu))
        self.application.add_handler(CommandHandler("status", self.check_all_status))
        self.application.add_handler(CommandHandler("debug", self.debug_rulesets))
        self.application.add_handler(CallbackQueryHandler(self.handle_callback))
    
    def create_domains_keyboard(self) -> InlineKeyboardMarkup:
        """Create inline keyboard with domain selection buttons"""
        keyboard = []
        
        for domain in self.domains:
            domain_name = domain.get("name", "Unknown")
            button = [InlineKeyboardButton(domain_name, callback_data=f"domain_{domain_name}")]
            keyboard.append(button)
        
        # Add status check button
        keyboard.append([InlineKeyboardButton("🔍 Durum Kontrol", callback_data="status_check")])
        
        return InlineKeyboardMarkup(keyboard)
    
    def create_domain_actions_keyboard(self, domain_name: str) -> InlineKeyboardMarkup:
        """Create inline keyboard for domain actions (On/Off)"""
        keyboard = [
            [
                InlineKeyboardButton("✅ Under Attack Mode ON", callback_data=f"enable_{domain_name}"),
                InlineKeyboardButton("❌ Under Attack Mode OFF", callback_data=f"disable_{domain_name}")
            ],
            [InlineKeyboardButton("🛡️ Custom Rules", callback_data=f"custom_rules_{domain_name}")],
            [InlineKeyboardButton("🔙 Geri", callback_data="back_to_domains")]
        ]
        return InlineKeyboardMarkup(keyboard)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = (
            "👋 Cloudflare Under Attack Mode Yönetim Botu\n\n"
            "Bu bot ile Cloudflare alan adlarınızın Under Attack modunu yönetebilirsiniz.\n\n"
            "Komutlar:\n"
            "/menu - Domain listesini göster\n"
            "/status - Tüm domainlerin durumunu kontrol et\n"
            "/debug - Rulesets bilgilerini göster (sorun giderme)\n\n"
            "Başlamak için /menu komutunu kullanın."
        )
        await update.message.reply_text(welcome_message)
    
    async def show_domains_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show domains selection menu"""
        if not self.domains:
            await update.message.reply_text("❌ Yapılandırma dosyasında domain bulunamadı.")
            return
        
        message = "📋 Lütfen yönetmek istediğiniz domain'i seçin:"
        keyboard = self.create_domains_keyboard()
        await update.message.reply_text(message, reply_markup=keyboard)
    
    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "back_to_domains":
            await self.show_domains_menu_callback(query)
        elif data == "status_check":
            await self.check_all_status_callback(query)
        elif data.startswith("domain_"):
            domain_name = data.replace("domain_", "")
            await self.show_domain_actions(query, domain_name)
        elif data.startswith("enable_"):
            domain_name = data.replace("enable_", "")
            await self.toggle_under_attack_mode(query, domain_name, enable=True)
        elif data.startswith("disable_"):
            domain_name = data.replace("disable_", "")
            await self.toggle_under_attack_mode(query, domain_name, enable=False)
        elif data.startswith("custom_rules_"):
            domain_name = data.replace("custom_rules_", "")
            await self.show_custom_rules(query, domain_name, context)
        elif data.startswith("toggle_rule_"):
            # Format: toggle_rule_{index}
            parts = data.replace("toggle_rule_", "")
            rule_index = int(parts)
            await self.toggle_custom_rule_by_index(query, context, rule_index)
        elif data.startswith("back_to_domain_"):
            domain_name = data.replace("back_to_domain_", "")
            await self.show_domain_actions(query, domain_name)
    
    async def show_domains_menu_callback(self, query):
        """Show domains menu from callback"""
        if not self.domains:
            await query.edit_message_text("❌ Yapılandırma dosyasında domain bulunamadı.")
            return
        
        message = "📋 Lütfen yönetmek istediğiniz domain'i seçin:"
        keyboard = self.create_domains_keyboard()
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def show_domain_actions(self, query, domain_name: str):
        """Show action buttons for selected domain"""
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Get current status
        # Support both 'api_key' and 'global_api_key' for backward compatibility
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        is_under_attack, error = cf_api.get_security_level()
        
        if error:
            status_text = f"⚠️ Durum kontrol edilemedi: {error}"
        else:
            status_text = "✅ AÇIK" if is_under_attack else "❌ KAPALI"
        
        message = (
            f"🌐 Domain: {domain_name}\n"
            f"📊 Mevcut Durum: {status_text}\n\n"
            f"Lütfen bir işlem seçin:"
        )
        
        keyboard = self.create_domain_actions_keyboard(domain_name)
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def toggle_under_attack_mode(self, query, domain_name: str, enable: bool):
        """Enable or disable Under Attack mode for a domain"""
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Show processing message
        action_text = "açılıyor" if enable else "kapatılıyor"
        await query.edit_message_text(f"⏳ {domain_name} için Under Attack modu {action_text}...")
        
        # Perform API call
        # Support both 'api_key' and 'global_api_key' for backward compatibility
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        success, error = cf_api.set_under_attack_mode(enable)
        
        if success:
            status_text = "✅ AÇIK" if enable else "❌ KAPALI"
            
            # If enabling, schedule auto-disable job
            if enable:
                self.schedule_auto_disable(domain_name, domain_config)
            # If disabling, cancel any existing auto-disable job
            else:
                self.cancel_auto_disable_job(domain_name)
            
            message = (
                f"✅ İşlem başarılı!\n\n"
                f"🌐 Domain: {domain_name}\n"
                f"📊 Yeni Durum: {status_text}"
            )
            if enable:
                hours = self.auto_disable_minutes // 60
                minutes = self.auto_disable_minutes % 60
                if hours > 0 and minutes > 0:
                    time_str = f"{hours} saat {minutes} dakika"
                elif hours > 0:
                    time_str = f"{hours} saat"
                else:
                    time_str = f"{minutes} dakika"
                message += f"\n\n⏰ Under Attack modu {time_str} sonra otomatik olarak kapatılacak."
        else:
            message = (
                f"❌ İşlem başarısız!\n\n"
                f"🌐 Domain: {domain_name}\n"
                f"⚠️ Hata: {error}"
            )
        
        keyboard = self.create_domain_actions_keyboard(domain_name)
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def check_all_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Check status of all domains via command"""
        await update.message.reply_text("⏳ Tüm domainlerin durumu kontrol ediliyor...")
        await self._check_all_status(update.message)
    
    async def debug_rulesets(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Debug command to show available rulesets for all domains"""
        if not self.domains:
            await update.message.reply_text("❌ Yapılandırma dosyasında domain bulunamadı.")
            return
        
        await update.message.reply_text("🔍 Rulesets bilgileri alınıyor...")
        
        for domain in self.domains:
            domain_name = domain.get("name", "Unknown")
            global_api_key = domain.get("global_api_key") or domain.get("api_key")
            
            cf_api = CloudflareAPI(
                zone_id=domain["zone_id"],
                global_api_key=global_api_key,
                email=domain["email"]
            )
            
            info, error = cf_api.get_available_rulesets_info()
            
            if error:
                message = f"❌ {domain_name}\nHata: {error}"
            else:
                message = f"🌐 {domain_name}\n\n{info}"
            
            await update.message.reply_text(message)
    
    async def check_all_status_callback(self, query):
        """Check status of all domains via callback"""
        await query.edit_message_text("⏳ Tüm domainlerin durumu kontrol ediliyor...")
        await self._check_all_status(query.message, edit=True)
    
    async def _check_all_status(self, message, edit: bool = False):
        """Internal method to check all domain statuses"""
        if not self.domains:
            text = "❌ Yapılandırma dosyasında domain bulunamadı."
            if edit:
                await message.edit_text(text)
            else:
                await message.reply_text(text)
            return
        
        status_messages = []
        
        for domain in self.domains:
            domain_name = domain.get("name", "Unknown")
            # Support both 'api_key' and 'global_api_key' for backward compatibility
            global_api_key = domain.get("global_api_key") or domain.get("api_key")
            cf_api = CloudflareAPI(
                zone_id=domain["zone_id"],
                global_api_key=global_api_key,
                email=domain["email"]
            )
            
            is_under_attack, error = cf_api.get_security_level()
            
            if error:
                status_icon = "⚠️"
                status_text = f"Hata: {error}"
            else:
                status_icon = "✅" if is_under_attack else "❌"
                status_text = "AÇIK" if is_under_attack else "KAPALI"
            
            status_messages.append(f"{status_icon} {domain_name}: {status_text}")
        
        result_message = "📊 Domain Under Attack Durumları:\n\n" + "\n".join(status_messages)
        result_message += "\n\n🔙 Ana menüye dönmek için /menu komutunu kullanın."
        
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Ana Menü", callback_data="back_to_domains")]
        ])
        
        if edit:
            await message.edit_text(result_message, reply_markup=keyboard)
        else:
            await message.reply_text(result_message, reply_markup=keyboard)
    
    async def show_custom_rules(self, query, domain_name: str, context: ContextTypes.DEFAULT_TYPE):
        """Show custom rules list for a domain"""
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Show loading message
        await query.edit_message_text(f"⏳ {domain_name} için Custom Rules yükleniyor...")
        
        # Get custom rules
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        rules, ruleset_id, error = cf_api.get_custom_rules()
        
        if error:
            message = (
                f"❌ Custom Rules alınamadı\n\n"
                f"🌐 Domain: {domain_name}\n"
                f"⚠️ Hata: {error}"
            )
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Geri", callback_data=f"back_to_domain_{domain_name}")]
            ])
            await query.edit_message_text(message, reply_markup=keyboard)
            return
        
        if not rules:
            message = (
                f"ℹ️ Custom Rules Bulunamadı\n\n"
                f"🌐 Domain: {domain_name}\n\n"
                f"Bu domain için henüz Custom Rule tanımlanmamış."
            )
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Geri", callback_data=f"back_to_domain_{domain_name}")]
            ])
            await query.edit_message_text(message, reply_markup=keyboard)
            return
        
        # Store rules in context for later retrieval
        context.user_data['custom_rules'] = {
            'domain_name': domain_name,
            'ruleset_id': ruleset_id,
            'rules': rules
        }
        
        # Create message with rules list
        rule_type = "Legacy Firewall Rules" if ruleset_id == "legacy" else "Custom Rules"
        message_parts = [f"🛡️ {rule_type} - {domain_name}\n"]
        keyboard_buttons = []
        
        for idx, rule in enumerate(rules):
            rule_id = rule.get("id", "unknown")
            rule_description = rule.get("description", "No description")
            is_enabled = rule.get("enabled", False)
            
            # Truncate long descriptions
            if len(rule_description) > 40:
                rule_description = rule_description[:37] + "..."
            
            status_icon = "✅" if is_enabled else "❌"
            status_text = "Aktif" if is_enabled else "Pasif"
            
            # Get events count (optional, might be None)
            events_count, _ = cf_api.get_firewall_events_last_24h(rule_id)
            events_text = f" | 📊 {events_count} events" if events_count is not None else ""
            
            message_parts.append(f"\n{idx + 1}. {rule_description}")
            message_parts.append(f"   {status_icon} Durum: {status_text}{events_text}")
            
            # Create toggle button
            toggle_text = "🔴 Pasif Et" if is_enabled else "🟢 Aktif Et"
            callback_data = f"toggle_rule_{idx}"
            
            keyboard_buttons.append([
                InlineKeyboardButton(f"{idx + 1}. {toggle_text}", callback_data=callback_data)
            ])
        
        message = "\n".join(message_parts)
        
        # Add back button
        keyboard_buttons.append([InlineKeyboardButton("🔙 Geri", callback_data=f"back_to_domain_{domain_name}")])
        
        keyboard = InlineKeyboardMarkup(keyboard_buttons)
        
        # Split message if too long (Telegram limit is 4096 characters)
        if len(message) > 4000:
            message = message[:3997] + "..."
        
        await query.edit_message_text(message, reply_markup=keyboard)
    
    async def toggle_custom_rule_by_index(self, query, context: ContextTypes.DEFAULT_TYPE, rule_index: int):
        """Toggle a custom rule by index (enable/disable)"""
        # Retrieve rules from context
        rules_data = context.user_data.get('custom_rules')
        
        if not rules_data:
            await query.edit_message_text("❌ Rule bilgisi bulunamadı. Lütfen Custom Rules listesini tekrar yükleyin.")
            return
        
        domain_name = rules_data['domain_name']
        ruleset_id = rules_data['ruleset_id']
        rules = rules_data['rules']
        
        if rule_index < 0 or rule_index >= len(rules):
            await query.edit_message_text("❌ Geçersiz rule index.")
            return
        
        rule = rules[rule_index]
        rule_id = rule.get("id")
        is_enabled = rule.get("enabled", False)
        
        # Determine new status
        enable = not is_enabled
        action_text = "aktif ediliyor" if enable else "pasif ediliyor"
        
        # Show loading message
        await query.edit_message_text(f"⏳ Custom Rule {action_text}...")
        
        # Get domain config
        domain_config = next((d for d in self.domains if d.get("name") == domain_name), None)
        
        if not domain_config:
            await query.edit_message_text(f"❌ Domain bulunamadı: {domain_name}")
            return
        
        # Toggle the rule
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        success, error = cf_api.toggle_custom_rule(ruleset_id, rule_id, enable)
        
        if success:
            # Show success message briefly, then reload custom rules list
            status_text = "✅ Aktif" if enable else "❌ Pasif"
            await query.edit_message_text(
                f"✅ İşlem başarılı!\n\n"
                f"Rule durumu: {status_text}\n\n"
                f"Custom Rules listesi yenileniyor..."
            )
            
            # Wait a moment before reloading
            import asyncio
            await asyncio.sleep(1)
            
            # Reload custom rules list
            await self.show_custom_rules(query, domain_name, context)
        else:
            message = (
                f"❌ İşlem başarısız!\n\n"
                f"⚠️ Hata: {error}\n\n"
                f"Lütfen tekrar deneyin."
            )
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Custom Rules'a Dön", callback_data=f"custom_rules_{domain_name}")]
            ])
            await query.edit_message_text(message, reply_markup=keyboard)
    
    def schedule_auto_disable(self, domain_name: str, domain_config: Dict):
        """
        Schedule auto-disable job for Under Attack mode after configured minutes
        
        Args:
            domain_name: Domain name
            domain_config: Domain configuration dictionary
        """
        # Cancel existing job if any
        self.cancel_auto_disable_job(domain_name)
        
        # Calculate execution time (configured minutes from now)
        execution_time = datetime.now() + timedelta(minutes=self.auto_disable_minutes)
        
        # Create job ID
        job_id = f"auto_disable_{domain_name}_{int(datetime.now().timestamp())}"
        
        # Schedule the job with application context
        self.scheduler.add_job(
            self._run_auto_disable_with_context,
            trigger=DateTrigger(run_date=execution_time),
            id=job_id,
            args=[domain_name, domain_config],
            replace_existing=True
        )
        
        # Store job ID
        self.active_jobs[domain_name] = job_id
        
        logger.info(f"Scheduled auto-disable job for {domain_name} at {execution_time}")
    
    def cancel_auto_disable_job(self, domain_name: str):
        """
        Cancel auto-disable job for a domain
        
        Args:
            domain_name: Domain name
        """
        if domain_name in self.active_jobs:
            job_id = self.active_jobs[domain_name]
            try:
                self.scheduler.remove_job(job_id)
                logger.info(f"Cancelled auto-disable job for {domain_name}")
            except Exception as e:
                logger.warning(f"Failed to cancel job {job_id}: {e}")
            finally:
                del self.active_jobs[domain_name]
    
    async def _run_auto_disable_with_context(self, domain_name: str, domain_config: Dict):
        """
        Wrapper to run auto_disable_under_attack
        
        Args:
            domain_name: Domain name
            domain_config: Domain configuration dictionary
        """
        await self.auto_disable_under_attack(domain_name, domain_config)
    
    async def auto_disable_under_attack(self, domain_name: str, domain_config: Dict):
        """
        Automatically disable Under Attack mode and send notification
        
        Args:
            domain_name: Domain name
            domain_config: Domain configuration dictionary
        """
        logger.info(f"Auto-disabling Under Attack mode for {domain_name}")
        
        # Create Cloudflare API client
        global_api_key = domain_config.get("global_api_key") or domain_config.get("api_key")
        cf_api = CloudflareAPI(
            zone_id=domain_config["zone_id"],
            global_api_key=global_api_key,
            email=domain_config["email"]
        )
        
        # Disable Under Attack mode
        success, error = cf_api.set_under_attack_mode(False)
        
        # Remove job from active jobs
        if domain_name in self.active_jobs:
            del self.active_jobs[domain_name]
        
        # Send notification to Telegram
        if self.telegram_chat_id:
            try:
                if success:
                    hours = self.auto_disable_minutes // 60
                    minutes = self.auto_disable_minutes % 60
                    if hours > 0 and minutes > 0:
                        time_str = f"{hours} saat {minutes} dakika"
                    elif hours > 0:
                        time_str = f"{hours} saat"
                    else:
                        time_str = f"{minutes} dakika"
                    
                    notification_message = (
                        f"✅ Under Attack Modu Otomatik Kapatıldı\n\n"
                        f"🌐 Domain: {domain_name}\n"
                        f"⏰ Zaman: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                        f"Under Attack modu {time_str} süre sonunda otomatik olarak pasif hale getirildi."
                    )
                else:
                    notification_message = (
                        f"⚠️ Under Attack Modu Kapatılamadı\n\n"
                        f"🌐 Domain: {domain_name}\n"
                        f"⏰ Zaman: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                        f"❌ Hata: {error}\n\n"
                        f"Lütfen manuel olarak kontrol edin."
                    )
                
                # Send message using application's bot instance
                await self.application.bot.send_message(
                    chat_id=self.telegram_chat_id,
                    text=notification_message
                )
                logger.info(f"Notification sent to Telegram for {domain_name}")
            except Exception as e:
                logger.error(f"Failed to send Telegram notification: {e}")
        else:
            logger.warning("Telegram chat ID not configured, notification not sent")
    
    def run(self):
        """Start the bot"""
        logger.info("Bot starting...")
        
        # Start scheduler when application starts
        async def post_init(app: Application):
            if not self.scheduler.running:
                self.scheduler.start()
                logger.info("Scheduler started for auto-disable jobs")
        
        self.application.post_init = post_init
        
        try:
            self.application.run_polling(allowed_updates=Update.ALL_TYPES)
        except KeyboardInterrupt:
            logger.info("Bot stopping...")
        finally:
            # Shutdown scheduler gracefully
            if self.scheduler.running:
                self.scheduler.shutdown(wait=True)
                logger.info("Scheduler stopped")


def main():
    """Main entry point"""
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Get bot token from environment
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        logger.error("Telegram bot token not found! Please set TELEGRAM_BOT_TOKEN environment variable or add it to config.json")
        return
    
    # Create and run bot
    bot = TelegramBot(token)
    bot.run()


if __name__ == "__main__":
    main()
