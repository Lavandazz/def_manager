"""перенос логики создания полей должэника"""

async def make_debtor_data_for_update(debtor, data: dict):
     # 1. Простые поля
            simple_fields = ["debtor_type", "name", "inn", "snils", "birthday"]
            for key in simple_fields:
                value = data.get(key)
                if value is not None:
                    setattr(debtor, key, value)
    
            # 2. Регион рождения
            birth_mode = data.get("birth_region_mode")
    
            if birth_mode == "existing":
                debtor.birth_region_id = data.get("birth_region_id")
    
            elif birth_mode == "new":
                city = data.get("new_birth_region_city")
                region_name = data.get("new_birth_region_name")
                if city:
                    region = await self.region_service.get_or_create_region(
                        city=city,
                        region_name=region_name,
                    )
                    debtor.birth_region_id = region.id
    
            # 3. Адрес прописки
            ra_mode = data.get("residential_address_mode")
    
            if ra_mode == "existing":
                new_id = data.get("residential_address_id")
                if new_id is not None:
                    # Если поле выбрано как пустое, то в бд ничего не меняем
                    # Присваиваем только не пустые значения
                    debtor.residential_address_id = new_id
    
            elif ra_mode == "new":
                # Получаем данные из формы
                street = data.get("new_ra_street")
                house = data.get("new_ra_house")
                city = data.get("new_ra_city")
                flat=int(data.get("new_ra_flat")) if data.get("new_ra_flat") else None
    
                if street and house and city:
                    region = await self.region_service.get_or_create_region(
                        city=city,
                        region_name=data.get("new_ra_region_name"),
                    )
                    address = await self.address_service.create_address(
                        street=street,
                        house=house,
                        building=data.get("new_ra_building"),
                    )
                    ra = await self.residential_service.create_address(
                        region_id=region.id if region else None,
                        address_id=address.id,
                        flat=flat
                    )
                    debtor.residential_address_id = ra.id
    
            accounts_data = data.get("accounts") or []
    