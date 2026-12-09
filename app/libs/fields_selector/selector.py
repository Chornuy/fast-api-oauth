from pydantic import BaseModel


class BaseModelFieldSelector(BaseModel):
    pass
    # @model_validator(mode="after")
    # def remove_fields(cls, values):
    #     for oneof_field in oneof_fields:
    #         if values[oneof_field] == cls.model_fields[oneof_field].default:
    #             values.pop(oneof_field)
    #         else:
    #             values[oneof_key] = values[oneof_field]
    #     return values
