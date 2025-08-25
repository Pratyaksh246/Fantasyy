import math
from typing import Dict, List, Tuple, Optional
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import settings
from app.models.player import Player
from app.models.round import PlayerScore, OwnershipSnapshot
from app.models.lineup import Lineup, LineupSlot

logger = structlog.get_logger()


class ScoringEngine:
    """Core scoring engine implementing ownership-adjusted scoring system"""
    
    def __init__(self):
        self.ownership_ref = settings.OWNERSHIP_REF  # 15%
        self.ownership_theta = settings.OWNERSHIP_THETA  # 1.4
        self.credits_ref = settings.CREDITS_REF  # 100 credits ($10)
    
    def calculate_raw_points(self, stats: Dict) -> float:
        """Calculate raw fantasy points from player statistics"""
        points = 0.0
        
        # Minutes played
        minutes = stats.get('minutes', 0)
        if 1 <= minutes < 60:
            points += 1
        elif minutes >= 60:
            points += 2
        
        # Goals (position-dependent)
        goals = stats.get('goals', 0)
        position = stats.get('position', 'MID')
        if position == 'FWD':
            points += goals * 4
        elif position == 'MID':
            points += goals * 5
        elif position == 'DEF':
            points += goals * 6
        elif position == 'GK':
            points += goals * 6
        
        # Assists
        points += stats.get('assists', 0) * 3
        
        # Clean sheets (GK/DEF only with 60+ minutes)
        if position in ['GK', 'DEF'] and minutes >= 60 and stats.get('clean_sheet', False):
            points += 4
        
        # Goals conceded (GK/DEF) - lose 1 point per 2 goals
        goals_conceded = stats.get('goals_conceded', 0)
        if position in ['GK', 'DEF']:
            points -= math.floor(goals_conceded / 2)
        
        # Saves (GK only) - 1 point per 3 saves
        if position == 'GK':
            saves = stats.get('saves', 0)
            points += math.floor(saves / 3)
        
        # Penalty saves
        points += stats.get('penalties_saved', 0) * 5
        
        # Cards and negatives
        points -= stats.get('yellow_cards', 0) * 1
        points -= stats.get('red_cards', 0) * 3
        points -= stats.get('own_goals', 0) * 2
        points -= stats.get('penalties_missed', 0) * 2
        
        # Bonus stats (optional)
        points += stats.get('penalty_won', 0) * 2
        points += stats.get('shots_on_target', 0) * 0.5
        
        return round(points, 2)
    
    def calculate_popularity_factor(self, ownership: float) -> float:
        """Calculate ownership penalty factor F_pop(O)"""
        try:
            # F_pop(O) = (O_ref / (O_ref + O))^theta
            factor = math.pow(
                self.ownership_ref / (self.ownership_ref + ownership),
                self.ownership_theta
            )
            return round(factor, 4)
        except (ZeroDivisionError, ValueError) as e:
            logger.error(f"Error calculating popularity factor: {e}")
            return 1.0
    
    def calculate_effective_points(self, raw_points: float, ownership: float, 
                                 discovery_bonus: float = 0.0) -> float:
        """Calculate ownership-adjusted effective points"""
        popularity_factor = self.calculate_popularity_factor(ownership)
        effective = raw_points * popularity_factor + discovery_bonus
        return round(effective, 2)
    
    def calculate_team_points(self, lineup_slots: List[Dict], player_scores: Dict[str, Dict],
                            ownership_data: Dict[str, float]) -> Tuple[float, Dict]:
        """Calculate capital-weighted team points"""
        total_points = 0.0
        breakdown = {
            'player_contributions': [],
            'total_raw_points': 0.0,
            'total_effective_points': 0.0,
            'captain_bonus': 0.0,
            'discovery_bonus': 0.0
        }
        
        for slot in lineup_slots:
            player_id = slot['player_id']
            stake_credits = slot['stake_credits']
            is_captain = slot.get('is_captain', False)
            
            if player_id not in player_scores:
                continue
            
            score_data = player_scores[player_id]
            raw_points = score_data['raw_points']
            ownership = ownership_data.get(player_id, 0.15)
            
            # Calculate effective points
            effective_points = self.calculate_effective_points(raw_points, ownership)
            
            # Apply capital weighting (stake relative to reference)
            stake_weight = stake_credits / self.credits_ref
            weighted_contribution = effective_points * stake_weight
            
            # Captain multiplier
            captain_multiplier = 2.0 if is_captain else 1.0
            final_contribution = weighted_contribution * captain_multiplier
            
            total_points += final_contribution
            
            # Track breakdown
            breakdown['player_contributions'].append({
                'player_id': player_id,
                'raw_points': raw_points,
                'effective_points': effective_points,
                'stake_weight': stake_weight,
                'captain_multiplier': captain_multiplier,
                'final_contribution': final_contribution
            })
            
            breakdown['total_raw_points'] += raw_points
            breakdown['total_effective_points'] += effective_points
            if is_captain:
                breakdown['captain_bonus'] += weighted_contribution  # Extra points from captain
        
        return round(total_points, 2), breakdown
    
    def calculate_discovery_bonus(self, player_id: str, ownership: float, 
                                position_rank: int, position: str) -> float:
        """Calculate discovery bonus for low-owned high performers"""
        discovery_threshold = 0.08  # 8% ownership
        max_position_rank = 5
        bonus_percentage = 0.1  # 10% bonus
        
        if ownership < discovery_threshold and position_rank <= max_position_rank:
            # Base points needed for calculation - would come from player score
            base_effective_points = 10.0  # This should be calculated from actual performance
            return base_effective_points * bonus_percentage
        
        return 0.0
    
    async def process_round_scoring(self, db: AsyncSession, round_id: str) -> Dict:
        """Process complete scoring for a round"""
        try:
            logger.info(f"Processing scoring for round {round_id}")
            
            # Get all lineups for this round
            lineup_query = select(Lineup).where(
                Lineup.round_id == round_id,
                Lineup.status == "COMMITTED"
            )
            result = await db.execute(lineup_query)
            lineups = result.scalars().all()
            
            # Get player scores for this round
            scores_query = select(PlayerScore).where(PlayerScore.round_id == round_id)
            result = await db.execute(scores_query)
            player_scores = {score.player_id: score for score in result.scalars().all()}
            
            # Get ownership data
            ownership_query = select(OwnershipSnapshot).where(OwnershipSnapshot.round_id == round_id)
            result = await db.execute(ownership_query)
            ownership_data = {snap.player_id: snap.ownership_share for snap in result.scalars().all()}
            
            # Calculate team points for each lineup
            lineup_results = []
            total_points_sum = 0.0
            
            for lineup in lineups:
                # Convert lineup slots to dict format
                slots = [{
                    'player_id': slot.player_id,
                    'stake_credits': slot.stake_credits,
                    'is_captain': slot.is_captain
                } for slot in lineup.slots]
                
                # Convert player scores to dict format
                scores_dict = {
                    pid: {
                        'raw_points': score.raw_points,
                        'effective_points': score.effective_points
                    } for pid, score in player_scores.items()
                }
                
                team_points, breakdown = self.calculate_team_points(
                    slots, scores_dict, ownership_data
                )
                
                lineup_results.append({
                    'lineup_id': lineup.id,
                    'user_id': lineup.user_id,
                    'team_points': team_points,
                    'breakdown': breakdown
                })
                
                total_points_sum += team_points
            
            # Calculate shares and rankings
            for i, result in enumerate(sorted(lineup_results, key=lambda x: x['team_points'], reverse=True)):
                result['rank'] = i + 1
                result['share'] = result['team_points'] / total_points_sum if total_points_sum > 0 else 0
            
            logger.info(f"Completed scoring for {len(lineup_results)} lineups in round {round_id}")
            
            return {
                'round_id': round_id,
                'total_lineups': len(lineup_results),
                'total_points_sum': total_points_sum,
                'results': lineup_results
            }
            
        except Exception as e:
            logger.error(f"Error processing round scoring: {e}")
            raise


class IndexEngine:
    """Calculate performance-based index pricing"""
    
    def __init__(self):
        self.form_window = settings.FORM_WINDOW  # 10 matches
        self.form_alpha = settings.FORM_ALPHA  # 0.08
        self.form_beta = settings.FORM_BETA  # 0.05
        self.form_lambda = settings.FORM_LAMBDA  # 0.30
    
    def calculate_z_score(self, player_points: List[float], position_points: List[List[float]]) -> float:
        """Calculate Z-score within position"""
        if not player_points or not position_points:
            return 0.0
        
        # Get recent performance
        recent_performance = sum(player_points[-self.form_window:]) / len(player_points[-self.form_window:])
        
        # Calculate position averages
        position_averages = [sum(points[-self.form_window:]) / len(points[-self.form_window:]) 
                           for points in position_points if points]
        
        if not position_averages:
            return 0.0
        
        position_mean = sum(position_averages) / len(position_averages)
        position_std = math.sqrt(sum((x - position_mean) ** 2 for x in position_averages) / len(position_averages))
        
        if position_std == 0:
            return 0.0
        
        return (recent_performance - position_mean) / position_std
    
    def calculate_streak(self, player_points: List[float], position_median: float) -> int:
        """Calculate consecutive above-median performances"""
        streak = 0
        for points in reversed(player_points):
            if points > position_median:
                streak += 1
            else:
                break
        return min(streak, 3)  # Cap at 3
    
    def calculate_form_multiplier(self, z_score: float, streak: int, previous_multiplier: float) -> float:
        """Calculate form multiplier with EMA smoothing"""
        # Bounded form calculation
        bounded_form = max(0.7, min(1.4, 1 + self.form_alpha * z_score + self.form_beta * streak))
        
        # EMA smoothing
        form_multiplier = (1 - self.form_lambda) * previous_multiplier + self.form_lambda * bounded_form
        
        return round(form_multiplier, 4)
    
    def calculate_popularity_pressure(self, ownership: float, target_ownership: float = 0.15) -> float:
        """Calculate popularity pressure factor"""
        kappa = 0.4  # Popularity pressure strength
        pressure = max(0.85, min(1.15, 1 - kappa * (ownership - target_ownership)))
        return round(pressure, 4)
    
    def calculate_index_price(self, base_price: float, form_multiplier: float, 
                            popularity_pressure: float) -> float:
        """Calculate final index price"""
        index_price = base_price * form_multiplier * popularity_pressure
        return round(index_price, 2)


class OwnershipTracker:
    """Track and calculate ownership metrics"""
    
    async def calculate_round_ownership(self, db: AsyncSession, round_id: str) -> Dict[str, Dict]:
        """Calculate ownership metrics for a round"""
        try:
            # Get all committed lineups for the round
            query = select(LineupSlot).join(Lineup).where(
                Lineup.round_id == round_id,
                Lineup.status == "COMMITTED"
            )
            result = await db.execute(query)
            slots = result.scalars().all()
            
            # Calculate totals per player
            player_stats = {}
            total_credits = 0.0
            total_lineups = len(set(slot.lineup_id for slot in slots))
            
            for slot in slots:
                if slot.player_id not in player_stats:
                    player_stats[slot.player_id] = {
                        'total_credits': 0.0,
                        'lineup_count': 0,
                        'captain_count': 0
                    }
                
                player_stats[slot.player_id]['total_credits'] += slot.stake_credits
                player_stats[slot.player_id]['lineup_count'] += 1
                if slot.is_captain:
                    player_stats[slot.player_id]['captain_count'] += 1
                
                total_credits += slot.stake_credits
            
            # Calculate ownership percentages
            ownership_data = {}
            for player_id, stats in player_stats.items():
                ownership_share = stats['total_credits'] / total_credits if total_credits > 0 else 0
                
                ownership_data[player_id] = {
                    'ownership_share': round(ownership_share, 4),
                    'total_credits': stats['total_credits'],
                    'lineup_count': stats['lineup_count'],
                    'captain_count': stats['captain_count'],
                    'is_over_owned': ownership_share > 0.25,
                    'is_under_owned': ownership_share < 0.10
                }
            
            return ownership_data
            
        except Exception as e:
            logger.error(f"Error calculating ownership for round {round_id}: {e}")
            return {}