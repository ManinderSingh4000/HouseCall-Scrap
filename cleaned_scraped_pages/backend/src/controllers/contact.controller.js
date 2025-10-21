import {Contact} from '../models/contact.model.js';
export const submitContactForm = async (req, res) => {
  try {
    const { name, email, phone, message, consent } = req.body;
    console.log("reqbody",req.body)

    if (!name || !email || !message) {
      return res.status(400).json({ message: 'Name, email, and message are required' });
    }

    const newContact = new Contact({
      name,
      email,
      phone,
      message,
      consent: consent === '1' || consent === true
    });

    await newContact.save();
    res.status(201).json({ message: 'Form submitted successfully!' });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Internal server error' });
  }
};
