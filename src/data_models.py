"""Pydantic data models for supply buffer optimizer."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class ConsumableItem(BaseModel):
    """品规数据模型 - 医疗物资消耗品规格信息"""

    department: str = Field(..., description="科室名称")
    category: Literal["high_value", "low_value", "expiry_sensitive", "normal"] = Field(
        default="normal", description="品规类别"
    )
    item_code: str = Field(..., description="品规编码")
    item_name: str = Field(..., description="品规名称")
    monthly_consumption_qty: List[float] = Field(
        ..., min_length=12, max_length=12, description="过去12个月的月度消耗量"
    )
    supplier_lead_time_days: float = Field(..., ge=0, description="供应商交付周期（天）")
    unit_cost: float = Field(..., gt=0, description="单位成本")
    stockout_cost_factor: float = Field(..., ge=0.1, le=10, description="缺货成本因子")
    overstock_cost_factor: float = Field(..., ge=0.1, le=10, description="过剩成本因子")

    @field_validator("monthly_consumption_qty")
    @classmethod
    def validate_consumption(cls, v: List[float]) -> List[float]:
        for qty in v:
            if qty < 0:
                raise ValueError("月度消耗量不能为负")
        return v


class PolicyConfig(BaseModel):
    """配置模型 - 安全库存策略配置"""

    service_level_target: float = Field(
        ..., ge=0.5, le=0.9999, description="目标服务水平"
    )
    safety_stock_method: Literal["z-score", "normal-approx", "simulation"] = Field(
        default="z-score", description="安全库存计算方法"
    )


class StockRecommendation(BaseModel):
    """推荐结果模型 - 安全库存推荐结果"""

    item_code: str = Field(..., description="品规编码")
    item_name: str = Field(..., description="品规名称")
    recommended_qty: float = Field(..., ge=0, description="推荐安全库存量")
    confidence_low: float = Field(..., ge=0, description="置信区间下限")
    confidence_high: float = Field(..., ge=0, description="置信区间上限")
    alert_level: Literal["overstock", "understock", "normal"] = Field(
        default="normal", description="预警等级"
    )
    degradation_note: Optional[str] = Field(
        None, description="降级说明（如数据不足或参数异常）"
    )
    low_confidence: bool = Field(default=False, description="是否低置信度")

    def model_post_init(self, __context) -> None:
        if self.confidence_low > self.confidence_high:
            raise ValueError("置信区间下限不能大于上限")