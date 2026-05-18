CREATE OR REPLACE FUNCTION public.verify_pin(input_pin TEXT, stored_hash TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN crypt(input_pin, stored_hash) = stored_hash;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;