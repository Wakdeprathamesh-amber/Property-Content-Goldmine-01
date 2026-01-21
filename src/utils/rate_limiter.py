"""
Adaptive Rate Limiter
Automatically adjusts delays based on rate limit detection
"""

import os
import time
import random
from typing import Optional
from src.utils.logger import setup_logger


class AdaptiveRateLimiter:
    """
    Adaptive rate limiter that adjusts delays based on rate limit detection.
    
    Automatically increases delays when rate limits are detected and can
    gradually decrease them when no rate limits occur for a period.
    """
    
    def __init__(
        self,
        initial_min: int = 5,
        initial_max: int = 10,
        max_min: int = 60,
        max_max: int = 120,
        min_min: int = 5,
        min_max: int = 10,
        increase_factor: float = 1.5,
        decrease_factor: float = 0.9,
        decrease_after_successes: int = 10
    ):
        """
        Initialize adaptive rate limiter
        
        Args:
            initial_min: Initial minimum delay in seconds (default: 5)
            initial_max: Initial maximum delay in seconds (default: 10)
            max_min: Maximum allowed minimum delay (default: 60)
            max_max: Maximum allowed maximum delay (default: 120)
            min_min: Minimum allowed minimum delay (default: 5)
            min_max: Minimum allowed maximum delay (default: 10)
            increase_factor: Factor to multiply delays on rate limit (default: 1.5)
            decrease_factor: Factor to multiply delays after successes (default: 0.9)
            decrease_after_successes: Number of successes before decreasing delays (default: 10)
        """
        self.logger = setup_logger(self.__class__.__name__)
        
        # Current delays
        self.delay_min = initial_min
        self.delay_max = initial_max
        
        # Limits
        self.max_min = max_min
        self.max_max = max_max
        self.min_min = min_min
        self.min_max = min_max
        
        # Adjustment factors
        self.increase_factor = increase_factor
        self.decrease_factor = decrease_factor
        self.decrease_after_successes = decrease_after_successes
        
        # Tracking
        self.rate_limit_count = 0
        self.success_count = 0
        self.total_requests = 0
        
        # Load from environment if available
        env_min = os.getenv('DELAY_MIN')
        env_max = os.getenv('DELAY_MAX')
        if env_min:
            self.delay_min = int(env_min)
        if env_max:
            self.delay_max = int(env_max)
        
        self.logger.info(
            f"✅ Adaptive rate limiter initialized: {self.delay_min}-{self.delay_max}s delays"
        )
    
    def wait(self):
        """Wait for a random delay between delay_min and delay_max"""
        delay = random.uniform(self.delay_min, self.delay_max)
        self.logger.info(f"  ⏳ Waiting {delay:.1f} seconds to avoid rate limiting...")
        time.sleep(delay)
        self.total_requests += 1
    
    def on_rate_limit(self, platform: Optional[str] = None):
        """
        Called when a rate limit is detected
        
        Args:
            platform: Platform name (optional, for logging)
        """
        self.rate_limit_count += 1
        self.success_count = 0  # Reset success count
        
        # Increase delays
        old_min = self.delay_min
        old_max = self.delay_max
        
        self.delay_min = min(int(self.delay_min * self.increase_factor), self.max_min)
        self.delay_max = min(int(self.delay_max * self.increase_factor), self.max_max)
        
        platform_str = f" for {platform}" if platform else ""
        self.logger.warning(
            f"⚠️ Rate limit detected{platform_str}. "
            f"Increased delays from {old_min}-{old_max}s to {self.delay_min}-{self.delay_max}s "
            f"(Total rate limits: {self.rate_limit_count})"
        )
        
        # Log to CloudWatch if available
        self._log_rate_limit_metric(platform)
    
    def on_success(self):
        """
        Called when a request succeeds without rate limiting
        
        Gradually decreases delays after multiple successes
        """
        self.success_count += 1
        self.total_requests += 1
        
        # Decrease delays after N successful requests
        if self.success_count >= self.decrease_after_successes:
            old_min = self.delay_min
            old_max = self.delay_max
            
            # Only decrease if above minimum
            if self.delay_min > self.min_min:
                self.delay_min = max(int(self.delay_min * self.decrease_factor), self.min_min)
            if self.delay_max > self.min_max:
                self.delay_max = max(int(self.delay_max * self.decrease_factor), self.min_max)
            
            # Only log if actually decreased
            if self.delay_min < old_min or self.delay_max < old_max:
                self.logger.info(
                    f"✅ {self.success_count} successful requests. "
                    f"Decreased delays from {old_min}-{old_max}s to {self.delay_min}-{self.delay_max}s"
                )
                self.success_count = 0  # Reset counter
    
    def get_current_delays(self) -> tuple:
        """Get current delay range"""
        return (self.delay_min, self.delay_max)
    
    def get_stats(self) -> dict:
        """Get statistics about rate limiting"""
        rate_limit_rate = (
            self.rate_limit_count / self.total_requests 
            if self.total_requests > 0 else 0
        )
        
        return {
            'delay_min': self.delay_min,
            'delay_max': self.delay_max,
            'rate_limit_count': self.rate_limit_count,
            'success_count': self.success_count,
            'total_requests': self.total_requests,
            'rate_limit_rate': rate_limit_rate
        }
    
    def _log_rate_limit_metric(self, platform: Optional[str] = None):
        """Log rate limit to CloudWatch if available (graceful degradation)"""
        try:
            import boto3
            cloudwatch = boto3.client('cloudwatch')
            
            metric_data = [{
                'MetricName': 'RateLimit',
                'Value': 1,
                'Unit': 'Count',
                'Timestamp': time.time()
            }]
            
            if platform:
                metric_data[0]['Dimensions'] = [
                    {'Name': 'Platform', 'Value': platform}
                ]
            
            cloudwatch.put_metric_data(
                Namespace='Scraping/RateLimiting',
                MetricData=metric_data
            )
        except ImportError:
            # boto3 not installed, skip silently
            pass
        except Exception as e:
            # CloudWatch not available or misconfigured, skip gracefully
            self.logger.debug(f"Could not log to CloudWatch: {e}")


# Global instance (can be shared across modules)
_global_rate_limiter: Optional[AdaptiveRateLimiter] = None


def get_rate_limiter() -> AdaptiveRateLimiter:
    """Get or create global rate limiter instance"""
    global _global_rate_limiter
    if _global_rate_limiter is None:
        _global_rate_limiter = AdaptiveRateLimiter()
    return _global_rate_limiter


def set_rate_limiter(limiter: AdaptiveRateLimiter):
    """Set global rate limiter instance"""
    global _global_rate_limiter
    _global_rate_limiter = limiter
