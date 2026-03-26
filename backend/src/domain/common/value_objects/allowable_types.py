from decimal import Decimal

type AllowableTypes = str | bool | Decimal | list[AllowableTypes] | dict[str | int | bool | Decimal, AllowableTypes]
