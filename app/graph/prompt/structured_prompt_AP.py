# structured output
from pydantic import BaseModel, Field
from typing_extensions import Annotated, TypedDict, Optional
from typing import List


class item_inv(TypedDict):
    "structure of each items in invoice"
    material_code:Annotated[
        Optional[str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number,article no"
    ]
    material_description: Annotated[
        Optional[str], None, ("description of each items,do not give other numbers,most time combination of character and number")
    ]
    material_quantity: Annotated[
        Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    PO_number: Annotated[
        Optional[str], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
    ]
    item_total_price: Annotated[
        Optional[float], None, "total net price of each items,also called as Amount,total,total price,Value"
    ]
    # 修改过，以前是unit_price
class Abstract_invoice(TypedDict):
    """structure of invoice。the key is invoice number, delivery note, supplier, net weight of each items, total net weight, net price of each items, Total amount//total//total price//total Value, country of origin, order number, quantity, part number,drawing number,incoterm,gross weight，shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    seller_name: Annotated[
        Optional[str], None, "Seller's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's Name"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    delivery_number: Annotated[
        Optional[List[str]], None, "delivery note number,also called as Delivery note,Delivery No.,Delivery number"
    ]
    incoterm: Annotated[
        Optional[str], None, "incoterm,also called as Incoterm,terms of delivery,Incoterm®2020,INCO terms,Delivery terms,Delivery conditions"
    ]

    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]

    total_good_value: Annotated[
        Optional[float], None, "Total price of this invoice, can also be called as total,total amount,total Value"
    ]
    item_inv: Annotated[
        Optional[List[item_inv]], None, "each items information(material_code,material_description,material_quantity,PO_number,item_total_price) in invoice"
    ]


class item_pk(TypedDict):
    """structure of each items in packing list:material_code,material_description,material_quantity,PO_number"""
    material_code: Annotated[
        Optional[
            str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number,article no"
    ]
    material_description: Annotated[
        Optional[str], None, (
            "description of each items,do not give other numbers,most time combination of character and number")
    ]
    material_quantity: Annotated[
        Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    PO_number: Annotated[
        Optional[
            str], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
    ]


class Abstract_pk(TypedDict):
    """structure of packing list"""
    """delivery note，country of origin，order number，quantity，part number,drawing number,incoterm,net weight,gross weight，shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    seller_name: Annotated[
        Optional[str], None, "Seller's name"
    ]
    consignee_name: Annotated[
        Optional[str], None, "consignee's Name"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    delivery_number: Annotated[
        Optional[List[str]], None, "delivery note number,also called as Delivery note,Delivery No.,Delivery number"
    ]
    # material_code: Annotated[
    #     Optional[List[
    #         str]], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number"
    # ]
    # material_description: Annotated[
    #     Optional[List[
    #         str]], None, "description of each items,do not give other numbers,most time combination of character and number"
    # ]
    # material_quantity: Annotated[
    #     Optional[List[int]], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty"
    # ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]

    item_pk: Annotated[
        Optional[List[
            item_pk]], None, "each items information(material_code,material_description,material_quantity,PO_number) in packing list"
    ]

class Abstract_bl(TypedDict):
    """structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    departure_date: Annotated[
        Optional[str], None, "Date of Issue/ Departure Date"
    ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
class Abstract_AN(TypedDict):
    """Arrival Notice structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    # departure_date: Annotated[
    #     Optional[str], None, "Date of Issue/ Departure Date"
    # ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
class Abstract_FI(TypedDict):
    """Fright Invoice structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    shipper_name: Annotated[
        Optional[str], None, "shipper's name"
    ]
    consignee_name : Annotated[
        Optional[str], None, "consignee's name"
    ]
    # commodity_name: Annotated[
    #     Optional[str], None, "commodity name"
    # ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    package_dimension: Annotated[
        Optional[List[str]], None, "Package Dimension(CBM),also called as VOLUME/ CBM"
    ]
    # departure_date: Annotated[
    #     Optional[str], None, "Date of Issue/ Departure Date"
    # ]
    # vessel_name: Annotated[
    #     Optional[str], None, "Vessel Name/Vessel"
    # ]
    port_of_loading: Annotated[
        Optional[str], None, "Port of Loading/P.O.L"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
    transportation_cost: Annotated[
        Optional[float], None, "Transportation Cost,also called as CHARGE (VND)"
    ]

# class item_co(TypedDict):
#     """structure of each items in Certification of Origin:material_code,material_description,material_quantity,PO_number"""
#     # material_code:Annotated[
#     #     Optional[str], None, "part number of each items,also called as Part number,material code,Customer material number,Customer product number"
#     # ]
#     # material_description: Annotated[
#     #     Optional[str], None, ("description of each items,do not give other numbers,most time combination of character and number")
#     # ]
#     material_quantity: Annotated[
#         Optional[int], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty"
#     ]
#     # PO_number: Annotated[
#     #     Optional[List[str]], None, "order number of each items,also called as Order number,order no.,your PO,PO#,Purchase order number,Purchase order no.,your number,Customer PO number"
#     # ]

class Abstract_CO(TypedDict):
    """Certification of Origin structure of BL.shipper's name,consinee's name,total gross weight,Package number//packing//pallets//Number of packages"""
    BL_no: Annotated[
        Optional[str], None, "Bill of lading number"
    ]
    seller_name: Annotated[
        Optional[str], None, "Good  Consigned from"
    ]
    consignee_name : Annotated[
        Optional[str], None, "Good  Consigned to"
    ]
    invoice_number: Annotated[
        Optional[List[str]], None, "invoice number"
    ]
    invoice_date: Annotated[
        Optional[List[str]], None, "Date of Invoice"
    ]
    material_quantity: Annotated[
        Optional[List[int]], None, "quantity of each items,also called as QTY,Quantity,ordered,Delivered qty,Order quantity"
    ]
    commodity_name: Annotated[
        Optional[str], None, "commodity name,also called as Cargo Description,Description of Good"
    ]
    package_type: Annotated[
        Optional[List[str]], None, "Package Types"
    ]
    package_quantity: Annotated[
        Optional[int], None, "total package number or No. of Pieces RCP in this document"
    ]
    total_gross_weight: Annotated[
        Optional[float], None, "total gross weight(kg)"
    ]
    departure_date: Annotated[
        Optional[str], None, "Date of Issue/ Departure Date"
    ]
    vessel_name: Annotated[
        Optional[str], None, "Vessel Name/Vessel"
    ]
    port_of_discharge: Annotated[
        Optional[str], None, "Port of Discharge/P.O.D"
    ]
    FOB_value: Annotated[
        Optional[float], None, "FOB Value"
    ]
    # item_co: Annotated[
    #     Optional[List[item_co]], None, "each items information(material_quantity) in Certification of Origin"
    # ]


class Abstract_pre_AP(TypedDict):
    """Always use this tool to structure your response to the user."""
    docu_type: Annotated[
        Optional[
            str], None, "What kind of document is it, Commercial Invoice, packing list, bill of lading,Arrival Notice,Freight Invoice ,Certification of Origin？Or Others？"
    ]

    unique_number: Annotated[
        Optional[
            str], None, "If document is invoice,packing list or Certification of Origin, the answer is ‘invoice number’. If document is bill of lading,Arrival Notice,Freight Invoice,the answer is bill of lading number. If it is other document, the answer is a unique number to represent the document.Do not include spaces in the answer"
    ]

    abstract_invoice: Annotated[
        Optional[list[
            Abstract_invoice]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Commercial Invoice, then output None. If it is Commercial Invoice, the key is Seller name,Consignee Name,Invoice number,Incoterm,Commodity Name,Total Good Value,item_inv"
    ]
    abstract_pk: Annotated[
        Optional[list[
            Abstract_pk]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not packing list, then output None. If it is packing list, the key is  Seller name,Consignee Name,Invoice number,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),item_pk"
    ]
    abstract_bl: Annotated[
        Optional[list[
            Abstract_bl]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not bill of lading, then output None.If it is bill of lading, the key is Shipper Name,Consignee Name,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Date of Issue/ Departure Date,Vessel Name/Vessel,Port of Loading/P.O.L,Port of Discharge/P.O.D."
    ]
    abstract_AN: Annotated[
        Optional[list[
            Abstract_AN]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Arrival Notice, then output None.If it is Arrival Notice, the key is Shipper Name,Consignee Name,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Vessel Name/Vessel,Port of Loading/P.O.L,Port of Discharge/P.O.D."
    ]
    abstract_FI: Annotated[
        Optional[list[
            Abstract_FI]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Freight Invoice,then output None.If it is Freight Invoice, the key is Shipper Name,Consignee Name,Package Type,Package Quantity,Gross Weight (kgs),Package Dimension(CBM),Bill of Lading no,Port of Loading/P.O.L,Port of Discharge/P.O.D.,Transportation Cost"
    ]
    abstract_CO: Annotated[
        Optional[list[
            Abstract_CO]], None, "The abstract of the document, output in dict format, depending on docu_type. If it is not Certification of Origin, then output None. If it is Certification of Origin, the key is  Seller name,Consignee Name,Invoice number,Date of Invoice,Commodity Name,Package Type,Package Quantity,Gross Weight (kgs),Date of Issue/ Departure Date,Vessel Name/Vessel,Port of Discharge/P.O.D,FOB Value,item_co."
    ]


