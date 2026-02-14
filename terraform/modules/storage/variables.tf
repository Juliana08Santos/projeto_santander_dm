variable "name_prefix" {
  type = string
}

variable "environment" {
  type = string
}

variable "bronze_lifecycle_days" {
  type    = number
  default = 90
}

variable "silver_lifecycle_days" {
  type    = number
  default = 180
}

variable "gold_lifecycle_days" {
  type    = number
  default = 365
}

variable "tags" {
  type    = map(string)
  default = {}
}
